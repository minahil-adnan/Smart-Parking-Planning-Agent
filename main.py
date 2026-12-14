
# SMART PARKING PLANNING AGENT
# Main Program

from planner import plan_parking
from knowledge_base import display_rules


# --------------------------------
# 1. PROJECT INFORMATION
# --------------------------------

def show_project_info():

    print("\n======================================")
    print("   SMART PARKING PLANNING AGENT")
    print("======================================")

    print("\nProject: Campus Smart Parking")
    print("Planning Algorithm: Dijkstra's Shortest Path")
    print("Starting Location: Entrance")

    print("\nPlanning Goal:")
    print("Find a reachable and available parking space.")


# --------------------------------
# 2. AVAILABLE ACTIONS
# --------------------------------

def show_actions():

    print("\nAVAILABLE ACTIONS")
    print("--------------------------------")

    print("1. Move from one connected location to another.")
    print("2. Check parking space availability.")
    print("3. Select a valid parking destination.")
    print("4. Avoid blocked roads and parking spaces.")
    print("5. Generate another plan when a road is blocked.")


# --------------------------------
# 3. SCENARIO TABLE
# --------------------------------

def show_scenarios():

    print("\nPARKING SCENARIO TABLE")
    print("=" * 75)

    print(
        f"{'Scenario':<22}"
        f"{'Situation':<30}"
        f"{'Expected Result':<23}"
    )

    print("-" * 75)

    scenarios = [
        (
            "Normal Parking",
            "Available spaces exist",
            "Select nearest space"
        ),
        (
            "Reserved Parking",
            "Parking_B is reserved",
            "Reject Parking_B"
        ),
        (
            "Blocked Parking",
            "Parking_D is blocked",
            "Reject Parking_D"
        ),
        (
            "Blocked Road",
            "Road_A to Parking_A blocked",
            "Select Parking_C"
        ),
        (
            "Invalid Destination",
            "Unknown parking space",
            "Reject destination"
        )
    ]

    for name, situation, result in scenarios:

        print(
            f"{name:<22}"
            f"{situation:<30}"
            f"{result:<23}"
        )

    print("=" * 75)


# --------------------------------
# 4. NORMAL PARKING SCENARIO
# --------------------------------

def normal_scenario():

    print("\nSCENARIO 1: NORMAL PARKING")
    print("--------------------------------")

    print("Initial State: Vehicle at Entrance")
    print("Goal State: Vehicle reaches available parking.")

    plan_parking()


# --------------------------------
# 5. BLOCKED ROAD SCENARIO
# --------------------------------

def blocked_road_scenario():

    print("\nSCENARIO 2: BLOCKED ROAD")
    print("--------------------------------")

    print("Situation: Road between Road_A and Parking_A is blocked.")
    print("The agent will search for another available destination.")

    blocked_roads = [("Parking_A", "Road_A")]

    print("\nReplanning started...")

    plan_parking(blocked_roads)


# --------------------------------
# 6. MAIN MENU
# --------------------------------

def main():

    show_project_info()

    while True:

        print("\n========== MAIN MENU ==========")

        print("1. Run Normal Parking Plan")
        print("2. Demonstrate Replanning")
        print("3. Display Knowledge Rules")
        print("4. Display Available Actions")
        print("5. Display Scenario Table")
        print("6. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":

            normal_scenario()

        elif choice == "2":

            blocked_road_scenario()

        elif choice == "3":

            display_rules()

        elif choice == "4":

            show_actions()

        elif choice == "5":

            show_scenarios()

        elif choice == "6":

            print("\nThank you for using Smart Parking Agent!")
            break

        else:

            print("\nInvalid choice. Please enter 1 to 6.")


# --------------------------------
# 7. PROGRAM START
# --------------------------------

if __name__ == "__main__":

    main()
