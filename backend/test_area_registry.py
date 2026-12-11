from area_registry import normalize_area

tests = [
    ("AK", "Pandora"),
    ("AK", "Pandora - The World of Avatar"),
    ("EPCOT", "Mexico"),
    ("EPCOT", "World Showcase - Mexico"),
    ("HS", "Galaxys Edge"),
    ("HS", "Star Wars Galaxy's Edge"),
    ("MK", "Magic Kingdom Hub"),
    ("MK", "Adventureland"),
]

for park, area in tests:

    result = normalize_area(
        park,
        area
    )

    print(
        f"{park}: {area} -> {result}"
    )