"""Static IR Validator and Control-Flow Analyzer for UHCR 6.0.

Validates IR structure, terminator discipline, branch/loop targets,
obvious unconditional infinite cycles, and static safety invariants
before native code generation or execution.
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from uhcr.compiler.ir import BasicBlock, Constant, Function, Instruction, Opcode, Type


TERMINATOR_OPCODES = frozenset({
    Opcode.RET,
    Opcode.JMP,
    Opcode.BR,
    Opcode.LOOP,
    Opcode.BREAK,
    Opcode.CONTINUE,
})


@dataclass
class IRDiagnostic:
    """Structured diagnostic emitted by static IR validation."""
    level: str  # "error" or "warning"
    code: str
    message: str
    block_label: Optional[str] = None
    inst_index: Optional[int] = None

    def __str__(self) -> str:
        loc = f"[{self.block_label}" + (f":{self.inst_index}" if self.inst_index is not None else "") + "]" if self.block_label else ""
        return f"{self.level.upper()} {self.code}{loc}: {self.message}"


class IRValidationError(ValueError):
    """Raised when static IR validation fails."""
    def __init__(self, diagnostics: List[IRDiagnostic]):
        self.diagnostics = diagnostics
        summary = "; ".join(str(d) for d in diagnostics)
        super().__init__(f"IR validation failed: {summary}")


@dataclass
class IRValidationResult:
    """Result of validating an IR Function."""
    valid: bool
    errors: List[IRDiagnostic] = field(default_factory=list)
    warnings: List[IRDiagnostic] = field(default_factory=list)
    cfg: Dict[str, List[str]] = field(default_factory=dict)
    unreachable_blocks: List[str] = field(default_factory=list)
    loop_headers: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            "valid": self.valid,
            "errors": [str(e) for e in self.errors],
            "warnings": [str(w) for w in self.warnings],
            "unreachable_blocks": self.unreachable_blocks,
            "loop_headers": self.loop_headers,
        }


def _extract_label(val) -> Optional[str]:
    if isinstance(val, Constant) and isinstance(val.value, str):
        return val.value
    return None


def validate_ir(func: Function, strict: bool = False) -> IRValidationResult:
    """Validate an IR Function's structure, CFG, loops, and static safety."""
    errors: List[IRDiagnostic] = []
    warnings: List[IRDiagnostic] = []
    cfg: Dict[str, List[str]] = {}

    if not func.blocks:
        errors.append(IRDiagnostic("error", "EMPTY_FUNCTION", f"Function '{func.name}' has no basic blocks"))
        return IRValidationResult(valid=False, errors=errors, warnings=warnings, cfg=cfg)

    block_map: Dict[str, BasicBlock] = {}
    for block in func.blocks:
        if block.label in block_map:
            errors.append(IRDiagnostic("error", "DUPLICATE_BLOCK", f"Duplicate block label '{block.label}'", block.label))
        else:
            block_map[block.label] = block
            cfg[block.label] = []

    known_labels = set(block_map.keys())
    ret_blocks: Set[str] = set()
    loop_headers: List[str] = []

    for block in func.blocks:
        if not block.instructions:
            errors.append(IRDiagnostic("error", "EMPTY_BLOCK", f"Basic block '{block.label}' is empty", block.label))
            continue

        for idx, inst in enumerate(block.instructions):
            is_last = idx == len(block.instructions) - 1

            if inst.opcode in TERMINATOR_OPCODES and not is_last:
                errors.append(IRDiagnostic(
                    "error",
                    "MID_BLOCK_TERMINATOR",
                    f"Terminator {inst.opcode.value} must be the last instruction in block",
                    block.label,
                    idx,
                ))

            if inst.opcode == Opcode.DIV and len(inst.args) >= 2:
                divisor = inst.args[1]
                if isinstance(divisor, Constant) and divisor.value == 0:
                    errors.append(IRDiagnostic(
                        "error",
                        "DIVISION_BY_ZERO",
                        "Static division/modulo by constant zero",
                        block.label,
                        idx,
                    ))

            if inst.opcode == Opcode.RET:
                ret_blocks.add(block.label)
                if func.return_type == Type.VOID and len(inst.args) > 0:
                    errors.append(IRDiagnostic(
                        "error",
                        "RET_TYPE_MISMATCH",
                        "Void function should not return a value",
                        block.label,
                        idx,
                    ))
                elif func.return_type != Type.VOID and len(inst.args) == 0:
                    errors.append(IRDiagnostic(
                        "error",
                        "RET_TYPE_MISMATCH",
                        f"Non-void function ({func.return_type}) must return a value",
                        block.label,
                        idx,
                    ))

            elif inst.opcode in (Opcode.JMP, Opcode.BREAK, Opcode.CONTINUE):
                if len(inst.args) != 1:
                    errors.append(IRDiagnostic(
                        "error",
                        "INVALID_TERMINATOR_ARGS",
                        f"{inst.opcode.value} requires 1 target label argument, got {len(inst.args)}",
                        block.label,
                        idx,
                    ))
                else:
                    target = _extract_label(inst.args[0])
                    if target is None or target not in known_labels:
                        errors.append(IRDiagnostic(
                            "error",
                            "UNKNOWN_LABEL",
                            f"{inst.opcode.value} targets unknown label '{target}'",
                            block.label,
                            idx,
                        ))
                    else:
                        cfg[block.label].append(target)

            elif inst.opcode in (Opcode.BR, Opcode.LOOP):
                if len(inst.args) != 3:
                    errors.append(IRDiagnostic(
                        "error",
                        "INVALID_TERMINATOR_ARGS",
                        f"{inst.opcode.value} requires 3 arguments (cond, true/body, false/exit), got {len(inst.args)}",
                        block.label,
                        idx,
                    ))
                else:
                    t_lbl = _extract_label(inst.args[1])
                    f_lbl = _extract_label(inst.args[2])
                    for lbl in (t_lbl, f_lbl):
                        if lbl is None or lbl not in known_labels:
                            errors.append(IRDiagnostic(
                                "error",
                                "UNKNOWN_LABEL",
                                f"{inst.opcode.value} targets unknown label '{lbl}'",
                                block.label,
                                idx,
                            ))
                        else:
                            cfg[block.label].append(lbl)
                    if inst.opcode == Opcode.LOOP:
                        loop_headers.append(block.label)
                        cond_val = inst.args[0]
                        if isinstance(cond_val, Constant) and bool(cond_val.value):
                            # Constant-true loop condition: remove false edge from effective exit paths
                            if f_lbl in cfg[block.label]:
                                cfg[block.label] = [t_lbl] if t_lbl else []

        last = block.instructions[-1]
        if last.opcode not in TERMINATOR_OPCODES:
            errors.append(IRDiagnostic(
                "error",
                "MISSING_TERMINATOR",
                f"Block '{block.label}' does not end with a terminator instruction (last={last.opcode.value})",
                block.label,
                len(block.instructions) - 1,
            ))

    # Forward reachability from entry block
    entry_label = func.blocks[0].label
    reachable: Set[str] = set()
    q = deque([entry_label])
    while q:
        cur = q.popleft()
        if cur in reachable:
            continue
        reachable.add(cur)
        for nxt in cfg.get(cur, ()):
            if nxt not in reachable:
                q.append(nxt)

    unreachable_blocks = [b.label for b in func.blocks if b.label not in reachable]
    for u_lbl in unreachable_blocks:
        diag = IRDiagnostic("error" if strict else "warning", "UNREACHABLE_BLOCK", f"Block '{u_lbl}' is unreachable from entry", u_lbl)
        if strict:
            errors.append(diag)
        else:
            warnings.append(diag)

    # Reverse reachability from RET blocks to detect obvious unconditional infinite cycles
    rev_cfg: Dict[str, List[str]] = {lbl: [] for lbl in known_labels}
    for src, dsts in cfg.items():
        for dst in dsts:
            rev_cfg.setdefault(dst, []).append(src)

    can_reach_ret: Set[str] = set()
    rq = deque(ret_blocks)
    while rq:
        cur = rq.popleft()
        if cur in can_reach_ret:
            continue
        can_reach_ret.add(cur)
        for prev in rev_cfg.get(cur, ()):
            if prev not in can_reach_ret:
                rq.append(prev)

    for lbl in reachable:
        if lbl not in can_reach_ret and cfg.get(lbl):
            errors.append(IRDiagnostic(
                "error",
                "INFINITE_LOOP",
                f"Block '{lbl}' is part of an unconditional cycle with no path to RET",
                lbl,
            ))

    return IRValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        cfg=cfg,
        unreachable_blocks=unreachable_blocks,
        loop_headers=loop_headers,
    )
