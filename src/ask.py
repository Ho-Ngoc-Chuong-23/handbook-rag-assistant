"""Ask one question from the terminal.   python src/ask.py "Một năm được nghỉ phép mấy ngày?" """
import argparse

from api import build_default_pipeline


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("question")
    parser.add_argument("--sources", action="store_true", help="also print the retrieved chunks")
    args = parser.parse_args()

    response = build_default_pipeline().ask(args.question)
    print(response.answer.text)
    if response.answer.note:
        print(f"\n(note: {response.answer.note})")
    if args.sources:
        print()
        for number, hit in enumerate(response.sources, start=1):
            print(f"[{number}] {hit.chunk.doc_title} > {hit.chunk.section} "
                  f"(score {hit.score:.2f}, coverage {hit.coverage:.2f})")


if __name__ == "__main__":
    main()
