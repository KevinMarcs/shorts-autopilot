"""Roda um estágio só se precisar — a "trava do que já deu certo".

    python step.py [--skip-if-fresh] --in A [--in B] --out X [--out Y] -- <comando do estágio>

Sem --skip-if-fresh: roda o comando sempre (rodada nova, sobrescreve).
Com --skip-if-fresh (retomar): se TODAS as saídas existem e são mais novas
que TODAS as entradas, não roda nada e sai 0. Uma rodada nova reescreve
theme.json primeiro, então tudo depois dele volta a ficar "velho" e roda.
Assim uma retomada depois de erro no estágio X pula 01..X-1 e paga só do X
em diante — sem gastar API de novo pelo que já saiu certo.

Útil como nó "Execute Command" de qualquer orquestrador (n8n, cron, Make) ou num script próprio.
"""
import argparse
import subprocess
import sys
from pathlib import Path


def fresh(ins: list[Path], outs: list[Path]) -> bool:
    if not outs or not all(o.exists() for o in outs):
        return False
    newest_in = max((i.stat().st_mtime for i in ins if i.exists()), default=0.0)
    return min(o.stat().st_mtime for o in outs) >= newest_in


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-if-fresh", action="store_true")
    ap.add_argument("--in", dest="ins", action="append", default=[])
    ap.add_argument("--out", dest="outs", action="append", default=[])
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
    if not cmd:
        ap.error("faltou o comando depois de --")
    outs = [Path(o) for o in args.outs]
    if args.skip_if_fresh and fresh([Path(i) for i in args.ins], outs):
        print(f"pulado (retomar): {', '.join(o.name for o in outs)} ja existe e e mais novo que as entradas")  # ASCII: evita erro de codificação no stdout do Windows
        return 0
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
