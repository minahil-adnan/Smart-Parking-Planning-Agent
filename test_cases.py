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


class SmartParkingTests(unittest.TestCase):

    def setUp(self):

        self.state = copy.deepcopy(initial_state)

    # Test 1
    def test_parking_a_available(self):

        self.assertTrue(
            is_valid_parking("Parking_A")
        )

    # Test 2
    def test_reserved_parking_rejected(self):

        self.assertFalse(
            is_valid_parking("Parking_B")
        )

    # Test 3
    def test_parking_c_available(self):

        self.assertTrue(
            is_valid_parking("Parking_C")
        )

    # Test 4
    def test_blocked_parking_rejected(self):

        self.assertFalse(
            is_valid_parking("Parking_D")
        )

    # Test 5
    def test_dijkstra_route_to_parking_a(self):

        result = find_path_with_cost(
            "Entrance",
            "Parking_A"
        )

        self.assertIsNotNone(result)

    # Test 6
    def test_route_starts_and_ends_correctly(self):

        path = find_path(
            "Entrance",
            "Parking_A"
        )

        self.assertIsNotNone(path)
        self.assertEqual(path[0], "Entrance")
        self.assertEqual(path[-1], "Parking_A")

    # Test 7
    def test_same_location(self):

        path = find_path(
            "Entrance",
            "Entrance"
        )

        self.assertEqual(
            path,
            ["Entrance"]
        )

    # Test 8
    def test_invalid_parking_rejected(self):

        self.assertFalse(
            is_valid_parking("Parking_X")
        )

    # Test 9
    def test_blocked_parking_connector(self):

        anchor = get_parking_anchor("Parking_A")

        path = find_path(
            "Entrance",
            "Parking_A",
            [(anchor, "Parking_A")]
        )

        self.assertIsNone(path)

    # Test 10
    def test_unknown_destination(self):

        path = find_path(
            "Entrance",
            "Unknown"
        )

        self.assertIsNone(path)

    # Test 11
    def test_invalid_vehicle_type(self):

        self.assertFalse(
            is_valid_vehicle_type("Truck")
        )

    # Test 12
    def test_motorcycle_incompatible_with_car_space(self):

        self.assertFalse(
            is_valid_parking(
                "Parking_A",
                self.state,
                "Motorcycle"
            )
        )

    # Test 13
    def test_vehicle_moves_to_connected_node(self):

        result = move_vehicle(
            self.state,
            get_parking_anchor("Parking_A")
        )

        self.assertTrue(result)

    # Test 14
    def test_disconnected_movement_rejected(self):

        result = move_vehicle(
            self.state,
            "Parking_C"
        )

        self.assertFalse(result)

    # Test 15
    def test_goal_reached_after_parking(self):

        path = find_path(
            "Entrance",
            "Parking_A"
        )

        for location in path[1:]:

            self.assertTrue(
                move_vehicle(self.state, location)
            )

        self.assertTrue(
            select_parking(
                self.state,
                "Parking_A"
            )
        )

        self.assertTrue(
            goal_test(self.state)
        )

    # Test 16
    def test_alternative_route_generation(self):

        paths = find_alternative_paths(
            "Parking_C",
            max_paths=3
        )

        self.assertGreaterEqual(
            len(paths),
            1
        )

        shortest = find_path_with_cost(
            "Entrance",
            "Parking_C"
        )

        self.assertEqual(
            paths[0][0],
            shortest[0]
        )

        self.assertEqual(
            paths[0][1],
            shortest[1]
        )

    # Test 17
    def test_blocked_connector_removes_parking_route(self):

        anchor = get_parking_anchor("Parking_A")

        paths = find_alternative_paths(
            "Parking_A",
            [(anchor, "Parking_A")]
        )

        self.assertEqual(paths, [])

    # Test 18
    def test_alternative_route_avoids_blocked_edge(self):

        anchor = get_parking_anchor("Parking_A")

        blocked_edge = (anchor, "Parking_A")

        paths = find_alternative_paths(
            "Parking_C",
            [blocked_edge],
            max_paths=3
        )

        self.assertGreaterEqual(
            len(paths),
            1
        )

        for distance, path in paths:

            route_edges = [
                frozenset((path[i], path[i + 1]))
                for i in range(len(path) - 1)
            ]

            self.assertNotIn(
                frozenset(blocked_edge),
                route_edges
            )

    # Test 19
    def test_parking_cannot_be_selected_before_arrival(self):

        result = select_parking(
            self.state,
            "Parking_A"
        )

        self.assertFalse(result)

    # Test 20
    def test_vehicle_cannot_move_through_blocked_road(self):

        anchor = get_parking_anchor("Parking_A")

        self.state["blocked_roads"] = [
            (anchor, "Parking_A")
        ]

        # Move from Entrance to the real road anchor.
        moved = move_vehicle(
            self.state,
            anchor
        )

        self.assertTrue(moved)

        # The blocked connection must reject movement.
        result = move_vehicle(
            self.state,
            "Parking_A"
        )

        self.assertFalse(result)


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

    runner = unittest.TextTestRunner(
        verbosity=2
    )

    result = runner.run(suite)

    print("\n--------------------------------")
    print("TOTAL TESTS:", result.testsRun)
    print("PASSED:", result.testsRun - len(result.failures) - len(result.errors))
    print("FAILED:", len(result.failures) + len(result.errors))

    if result.wasSuccessful():
        print("\nALL TESTS PASSED!")
    else:
        print("\nSOME TESTS NEED ATTENTION.")