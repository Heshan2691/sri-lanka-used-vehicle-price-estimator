from src.validate_records import parse_engine_capacity


def main():

    test_cases = [
        ("1,400 cc", 1400),
        ("1,000 cc", 1000),
        ("1,500 cc", 1500),
        ("2,000 cc", 2000),
        ("1000", 1000),
        ("1.5L", 1500),
        ("1.5 L", 1500),
        ("660 cc", 660),
        ("145", 145),
        ("-", None),
        (None, None),
    ]

    print("\nENGINE VALIDATION TESTS")
    print("=" * 50)

    for original, expected in test_cases:

        actual = parse_engine_capacity(original)

        print(f"{str(original):15} -> {actual}")

        assert actual == expected, (
            f"Failed: {original}. "
            f"Expected {expected}, got {actual}"
        )

    print("\nAll engine validation tests passed!")


if __name__ == "__main__":
    main()