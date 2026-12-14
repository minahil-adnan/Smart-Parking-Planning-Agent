
# SMART PARKING PLANNING AGENT
# Knowledge Base and Logical Rules

# Rule 1: A vehicle must enter through the entrance.
RULE_1 = "Vehicle starts from the campus entrance."

# Rule 2: Only available parking spaces can be selected.
RULE_2 = "Parking space must be available."

# Rule 3: Reserved parking cannot be selected by normal vehicles.
RULE_3 = "Reserved spaces are not available for normal vehicles."

# Rule 4: Blocked parking spaces cannot be selected.
RULE_4 = "Blocked parking spaces cannot be used."

# Rule 5: Blocked roads cannot be used.
RULE_5 = "Vehicle must avoid blocked roads."

# Rule 6: The vehicle must follow connected roads.
RULE_6 = "Vehicle can move only through connected locations."

# Rule 7: A valid parking space must be reachable.
RULE_7 = "Parking destination must be reachable."

# Rule 8: The vehicle must have a valid type.
RULE_8 = "Vehicle type must be valid."

# Rule 9: Small cars can use normal parking spaces.
RULE_9 = "Cars can use normal available spaces."

# Rule 10: Motorcycles can use motorcycle spaces.
RULE_10 = "Motorcycles can use motorcycle parking spaces."

# Rule 11: Accessible spaces are reserved for eligible vehicles.
RULE_11 = "Accessible spaces require an eligible vehicle."

# Rule 12: Shorter routes are preferred.
RULE_12 = "Prefer shorter routes when possible."

# Rule 13: Avoid unnecessary movements.
RULE_13 = "Avoid unnecessary road movements."

# Rule 14: Parking space must match vehicle requirements.
RULE_14 = "Vehicle and parking space must be compatible."

# Rule 15: A parking space can be occupied.
RULE_15 = "Occupied parking spaces cannot be selected."

# Rule 16: Replanning is required if a road becomes blocked.
RULE_16 = "Find another route when the current route is blocked."


# Store all rules in one list
KNOWLEDGE_RULES = [
    RULE_1,
    RULE_2,
    RULE_3,
    RULE_4,
    RULE_5,
    RULE_6,
    RULE_7,
    RULE_8,
    RULE_9,
    RULE_10,
    RULE_11,
    RULE_12,
    RULE_13,
    RULE_14,
    RULE_15,
    RULE_16
]


# Function to display knowledge rules
def display_rules():

    print("\nSMART PARKING KNOWLEDGE BASE")
    print("--------------------------------")

    for number, rule in enumerate(KNOWLEDGE_RULES, start=1):
        print(f"Rule {number}: {rule}")

    print("\nTotal Knowledge Rules:", len(KNOWLEDGE_RULES))


# Run the knowledge base
if __name__ == "__main__":
    display_rules()
