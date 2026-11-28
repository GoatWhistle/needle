from speech.adapter.gigaam_weights import prepare_weights
from speech.settings import model_directory


def main() -> None:
    path = prepare_weights(model_directory())
    print(f"Prepared GigaAM checkpoint at {path}")


if __name__ == "__main__":
    main()
