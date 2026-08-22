"""Interface en ligne de commande."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .compare import AyahResult, WordStatus, arrondi, compare_passage
from .quran import QuranDataError, default_quran
from .transcription import TranscriptionError, transcribe_file

_STATUS_MARK = {
    WordStatus.CORRECT: "ok",
    WordStatus.MISSING: "manque",
    WordStatus.EXTRA: "en trop",
    WordStatus.SUBSTITUTED: "au lieu de",
}


def _print_report(results: list[AyahResult], transcription: str, verbose: bool) -> None:
    total = sum(r.comparison.reference_length for r in results)
    correct = sum(r.comparison.correct for r in results)
    print(f"Transcription : {transcription}")
    print()
    for result in results:
        comparison = result.comparison
        percent = int(arrondi(comparison.accuracy * 100, 0))
        print(f"Ayah {result.ayah.number:>3} — {percent:>3}%  {result.ayah.text}")
        if verbose or comparison.errors:
            for word in comparison.errors:
                if word.status is WordStatus.SUBSTITUTED:
                    detail = f"    · «{word.recited}» {_STATUS_MARK[word.status]} «{word.expected}»"
                elif word.status is WordStatus.MISSING:
                    detail = f"    · «{word.expected}» {_STATUS_MARK[word.status]}"
                else:
                    detail = f"    · «{word.recited}» {_STATUS_MARK[word.status]}"
                print(detail)
    print()
    overall = int(arrondi(correct / total * 100, 0)) if total else 0
    print(f"Score global : {overall}%  ({correct}/{total} mots)")


def _cmd_surahs(args: argparse.Namespace) -> int:
    quran = default_quran()
    for number in sorted(quran.surahs):
        surah = quran.surahs[number]
        print(f"{number:>3}  {surah.transliteration:<12} {surah.name}  ({len(surah.ayat)} ayat)")
    return 0


def _cmd_text(args: argparse.Namespace) -> int:
    passage = default_quran().passage(args.surah, args.start, args.end)
    for ayah in passage:
        print(f"{ayah.number:>3}  {ayah.text}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    if args.text is not None:
        transcription = args.text
    else:
        transcription = transcribe_file(args.audio)

    passage = default_quran().passage(args.surah, args.start, args.end)
    results = compare_passage(passage, transcription)

    if args.json:
        payload = {
            "surah": args.surah,
            "transcription": transcription,
            "ayat": [r.to_dict() for r in results],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _print_report(results, transcription, verbose=args.verbose)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recitation-coran",
        description="Evalue une recitation du Coran par rapport au texte de reference.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    surahs = subparsers.add_parser("surahs", help="Lister les sourates disponibles")
    surahs.set_defaults(func=_cmd_surahs)

    text = subparsers.add_parser("text", help="Afficher le texte d'un passage")
    text.add_argument("surah", type=int, help="Numero de la sourate")
    text.add_argument("--start", type=int, default=None, help="Premiere ayah (defaut : 1)")
    text.add_argument("--end", type=int, default=None, help="Derniere ayah (defaut : fin)")
    text.set_defaults(func=_cmd_text)

    check = subparsers.add_parser("check", help="Evaluer une recitation")
    source = check.add_mutually_exclusive_group(required=True)
    source.add_argument("--audio", type=Path, help="Fichier audio a transcrire puis evaluer")
    source.add_argument("--text", help="Transcription deja disponible (aucun appel API)")
    check.add_argument("--surah", type=int, required=True, help="Numero de la sourate recitee")
    check.add_argument("--start", type=int, default=None, help="Premiere ayah (defaut : 1)")
    check.add_argument("--end", type=int, default=None, help="Derniere ayah (defaut : fin)")
    check.add_argument("--json", action="store_true", help="Sortie JSON")
    check.add_argument("-v", "--verbose", action="store_true", help="Detailler chaque ayah")
    check.set_defaults(func=_cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (QuranDataError, TranscriptionError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
