from src.normalize_records import (
    normalize_engine_cc,
    normalize_mileage_km,
)


def main():

    print("\nENGINE CAPACITY TESTS")
    print("=" * 40)

    engine_tests = [
        ("1000 cc", 1000),
        ("1500cc", 1500),
        ("1.5L", 1500),
        ("1.5 L", 1500),
        ("2.0 litre", 2000),
        ("660 cc", 660),
    ]

    for original, expected in engine_tests:

        actual = normalize_engine_cc(original)

        print(
            f"{original:15} -> {actual} cc"
        )

        assert actual == expected

    print("\nMILEAGE TESTS")
    print("=" * 40)

    mileage_tests = [
        ("80,000 km", 80000),
        ("80,000 miles", 128748),
        ("120000 km", 120000),
        ("75,000 mi", 120701),
    ]

    for original, expected in mileage_tests:

        actual, issue = normalize_mileage_km(original)

        print(
            f"{original:15} -> {actual} km"
        )

        assert actual == expected
        assert issue is None

    print("\nAll normalization tests passed!")


if __name__ == "__main__":
    main()