
# ==========================================================
# SMART PARKING PLANNING AGENT
# MMC GENERAL HOSPITAL - TEST CASES
# ==========================================================

import copy
import unittest

from planner import (
    parking_graph,
    parking_spaces,
    initial_state,
    move_vehicle,
    select_parking,
    goal_test,
    is_valid_parking,
    is_valid_vehicle_type,
    find_path,
    find_path_with_cost,
    find_alternative_paths,
    get_parking_anchor
)


def move_along_path(state, path):
    """Move the vehicle through every location in a valid path."""

    if not path:
        return False

    for location in path[1:]:
        if not move_vehicle(state, location):
            return False

    return True


class SmartParkingTests(unittest.TestCase):

    def setUp(self):
        self.state = copy.deepcopy(initial_state)

    # TEST 1
    def test_parking_a_available(self):
        self.assertTrue(is_valid_parking("Parking_A"))

    # TEST 2
    def test_reserved_parking_rejected(self):
        self.assertFalse(is_valid_parking("Parking_B"))

    # TEST 3
    def test_parking_c_available(self):
        self.assertTrue(is_valid_parking("Parking_C"))

    # TEST 4
    def test_blocked_parking_rejected(self):
        self.assertFalse(is_valid_parking("Parking_D"))

    # TEST 5
    def test_dijkstra_route_to_parking_a(self):
        result = find_path_with_cost("Entrance", "Parking_A")
        self.assertIsNotNone(result)
        self.assertGreaterEqual(result[0], 0)

    # TEST 6
    def test_route_starts_and_ends_correctly(self):
        path = find_path("Entrance", "Parking_A")
        self.assertIsNotNone(path)
        self.assertEqual(path[0], "Entrance")
        self.assertEqual(path[-1], "Parking_A")

    # TEST 7
    def test_same_location(self):
        self.assertEqual(
            find_path("Entrance", "Entrance"),
            ["Entrance"]
        )

    # TEST 8
    def test_invalid_parking_rejected(self):
        self.assertFalse(is_valid_parking("Parking_X"))

    # TEST 9
    def test_blocked_parking_connector(self):
        anchor = get_parking_anchor("Parking_A")

        path = find_path(
            "Entrance",
            "Parking_A",
            [(anchor, "Parking_A")]
        )

        self.assertIsNone(path)

    # TEST 10
    def test_unknown_destination(self):
        self.assertIsNone(find_path("Entrance", "Unknown"))

    # TEST 11
    def test_invalid_vehicle_type(self):
        self.assertFalse(is_valid_vehicle_type("Truck"))

    # TEST 12
    def test_motorcycle_incompatible_with_car_space(self):
        self.assertFalse(
            is_valid_parking(
                "Parking_A",
                self.state,
                "Motorcycle"
            )
        )

    # TEST 13
    def test_vehicle_moves_to_connected_node(self):
        first_step = find_path("Entrance", "Parking_A")

        self.assertIsNotNone(first_step)
        self.assertGreaterEqual(len(first_step), 2)

        result = move_vehicle(
            self.state,
            first_step[1]
        )

        self.assertTrue(result)

    # TEST 14
    def test_disconnected_movement_rejected(self):
        self.assertFalse(
            move_vehicle(self.state, "Parking_C")
        )

    # TEST 15
    def test_goal_reached_after_parking(self):
        path = find_path("Entrance", "Parking_A")

        self.assertIsNotNone(path)
        self.assertTrue(move_along_path(self.state, path))

        self.assertTrue(
            select_parking(self.state, "Parking_A")
        )

        self.assertTrue(goal_test(self.state))

    # TEST 16
    def test_alternative_route_generation(self):
        paths = find_alternative_paths(
            "Parking_C",
            max_paths=3
        )

        self.assertGreaterEqual(len(paths), 1)

        shortest = find_path_with_cost(
            "Entrance",
            "Parking_C"
        )

        self.assertIsNotNone(shortest)

        self.assertAlmostEqual(
            paths[0][0],
            shortest[0]
        )

        self.assertEqual(
            paths[0][1],
            shortest[1]
        )

    # TEST 17
    def test_blocked_connector_removes_parking_route(self):
        anchor = get_parking_anchor("Parking_A")

        paths = find_alternative_paths(
            "Parking_A",
            [(anchor, "Parking_A")]
        )

        self.assertEqual(paths, [])

    # TEST 18
    def test_alternative_route_avoids_blocked_edge(self):
        anchor = get_parking_anchor("Parking_A")
        blocked_edge = frozenset((anchor, "Parking_A"))

        paths = find_alternative_paths(
            "Parking_C",
            [(anchor, "Parking_A")],
            max_paths=3
        )

        self.assertGreaterEqual(len(paths), 1)

        for distance, path in paths:
            route_edges = [
                frozenset((path[i], path[i + 1]))
                for i in range(len(path) - 1)
            ]

            self.assertNotIn(blocked_edge, route_edges)

    # TEST 19
    def test_parking_cannot_be_selected_before_arrival(self):
        self.assertFalse(
            select_parking(self.state, "Parking_A")
        )

    # TEST 20
    def test_vehicle_cannot_move_through_blocked_road(self):
        anchor = get_parking_anchor("Parking_A")

        # First travel from Entrance to the parking anchor.
        path_to_anchor = find_path("Entrance", anchor)

        self.assertIsNotNone(path_to_anchor)
        self.assertTrue(
            move_along_path(self.state, path_to_anchor)
        )

        # Block the connection between the anchor and Parking A.
        self.state["blocked_roads"] = [
            (anchor, "Parking_A")
        ]

        # Movement through the blocked connection must fail.
        self.assertFalse(
            move_vehicle(self.state, "Parking_A")
        )


# ==========================================================
# RUN ALL TESTS
# ==========================================================

if __name__ == "__main__":

    print("\nSMART PARKING SYSTEM")
    print("MMC GENERAL HOSPITAL - PESHAWAR")
    print("--------------------------------")

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        SmartParkingTests
    )

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    passed = (
        result.testsRun
        - len(result.failures)
        - len(result.errors)
    )

    print("\n--------------------------------")
    print("TOTAL TESTS:", result.testsRun)
    print("PASSED:", passed)
    print("FAILED:", len(result.failures) + len(result.errors))

    if result.wasSuccessful():
        print("\nALL 20 TESTS PASSED!")
    else:
        print("\nSOME TESTS NEED ATTENTION.")
