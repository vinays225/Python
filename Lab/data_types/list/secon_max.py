def second_largest(values):
    if len(values) < 2:
        raise ValueError("At least two values are required")
    return sorted(values)[-2]


values = [1, 2, 3, 4, 5, 6, 7, 8]
print(second_largest(values))