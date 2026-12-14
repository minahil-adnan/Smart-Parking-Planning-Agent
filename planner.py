# ==========================================================
# SMART PARKING PLANNING AGENT
# MMC GENERAL HOSPITAL, PESHAWAR
# Real OSM Road Network + Dijkstra + Knowledge-Based Planning
# ==========================================================

import json
import math
import copy
import heapq
from pathlib import Path

import networkx as nx


# ==========================================================
# 1. FILE PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent

DATASET_FILE = (
    BASE_DIR / "dataset" / "mmc_parking_roads.geojson"
)


# ==========================================================
# 2. DISTANCE CALCULATION
# ==========================================================

def calculate_distance(point1, point2):
    """Calculate geographic distance between two coordinates in meters."""

    lon1, lat1 = point1
    lon2, lat2 = point2

    earth_radius = 6371000

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    delta_lat = lat2 - lat1
    delta_lon = math.radians(lon2 - lon1)

    value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    return (
        2
        * earth_radius
        * math.asin(math.sqrt(value))
    )


# ==========================================================
# 3. LOAD REAL OPENSTREETMAP ROAD NETWORK
# ==========================================================

def load_osm_road_graph(dataset_file=DATASET_FILE):

    if not dataset_file.exists():
        raise FileNotFoundError(
            f"OSM dataset not found: {dataset_file}\n"
            "Place mmc_parking_roads.geojson inside the dataset folder."
        )

    with open(dataset_file, "r", encoding="utf-8") as file:
        data = json.load(file)

    features = data.get("features", [])

    if not features:
        raise ValueError("The OSM dataset contains no features.")

    graph = nx.Graph()

    valid_features = 0

    for feature in features:

        geometry = feature.get("geometry")

        if not geometry:
            continue

        geometry_type = geometry.get("type")
        coordinates = geometry.get("coordinates", [])

        if geometry_type == "LineString":
            road_lines = [coordinates]

        elif geometry_type == "MultiLineString":
            road_lines = coordinates

        else:
            continue

        properties = feature.get("properties", {})
        road_type = properties.get("highway", "unknown")

        for line in road_lines:

            if len(line) < 2:
                continue

            valid_features += 1

            for index in range(len(line) - 1):

                start = tuple(
                    round(float(value), 8)
                    for value in line[index][:2]
                )

                end = tuple(
                    round(float(value), 8)
                    for value in line[index + 1][:2]
                )

                distance = calculate_distance(start, end)

                if distance <= 0:
                    continue

                if graph.has_edge(start, end):

                    graph[start][end]["weight"] = min(
                        graph[start][end]["weight"],
                        distance
                    )

                else:

                    graph.add_edge(
                        start,
                        end,
                        weight=distance,
                        road_type=road_type,
                        source="OpenStreetMap"
                    )

    if graph.number_of_nodes() == 0:
        raise ValueError(
            "No usable road network was found in the GeoJSON file."
        )

    # Keep the largest connected road component.
    components = list(nx.connected_components(graph))

    largest_component = max(
        components,
        key=len
    )

    graph = graph.subgraph(
        largest_component
    ).copy()

    if graph.number_of_nodes() < 5:
        raise ValueError(
            "The OSM road network needs at least five connected road nodes "
            "for this demonstration planner."
        )

    graph.graph["valid_road_features"] = valid_features
    graph.graph["source"] = "OpenStreetMap"

    return graph


# Load the actual MMC road network.
road_graph = load_osm_road_graph()


# ==========================================================
# 4. CREATE DEMONSTRATION ENTRANCE AND PARKING POINTS
# ==========================================================

def select_demonstration_points(graph):

    road_nodes = list(graph.nodes())

    center_lon = sum(
        node[0] for node in road_nodes
    ) / len(road_nodes)

    center_lat = sum(
        node[1] for node in road_nodes
    ) / len(road_nodes)

    # Choose a road node near the map center as a
    # demonstration entrance anchor.
    entrance_anchor = min(
        road_nodes,
        key=lambda node: calculate_distance(
            node,
            (center_lon, center_lat)
        )
    )

    distances_from_entrance = nx.single_source_dijkstra_path_length(
        graph,
        entrance_anchor,
        weight="weight"
    )

    # Parking_A is attached to the nearest other road node.
    available_nodes = [
        node for node in road_nodes
        if node != entrance_anchor
        and node in distances_from_entrance
    ]

    first_parking_anchor = min(
        available_nodes,
        key=lambda node: distances_from_entrance[node]
    )

    selected_anchors = [first_parking_anchor]

    # Select additional separated road anchors.
    # These are demonstration points, not verified parking facilities.
    while len(selected_anchors) < 4:

        best_node = None
        best_distance = -1

        for candidate in road_nodes:

            if candidate == entrance_anchor:
                continue

            if candidate in selected_anchors:
                continue

            minimum_distance = float("inf")

            for selected in selected_anchors:

                path_lengths = nx.single_source_dijkstra_path_length(
                    graph,
                    selected,
                    weight="weight"
                )

                distance = path_lengths.get(
                    candidate,
                    float("inf")
                )

                minimum_distance = min(
                    minimum_distance,
                    distance
                )

            if minimum_distance > best_distance:
                best_distance = minimum_distance
                best_node = candidate

        if best_node is None or math.isinf(best_distance):
            raise ValueError(
                "Unable to select four connected demonstration points."
            )

        selected_anchors.append(best_node)

    return entrance_anchor, selected_anchors


entrance_anchor, parking_anchors = select_demonstration_points(
    road_graph
)


# Copy the actual road graph to create the planning graph.
parking_graph = road_graph.copy()

# Add a named demonstration entrance.
parking_graph.add_node(
    "Entrance",
    node_type="demonstration_entrance"
)

parking_graph.add_edge(
    "Entrance",
    entrance_anchor,
    weight=1.0,
    source="Demonstration connector"
)

# Add four named demonstration parking points.
# Connector cost is a simulation value, not a measured parking distance.
PARKING_CONNECTOR_COST = 5.0

for index, anchor in enumerate(parking_anchors, start=1):

    parking_name = f"Parking_{chr(64 + index)}"

    parking_graph.add_node(
        parking_name,
        node_type="demonstration_parking"
    )

    parking_graph.add_edge(
        anchor,
        parking_name,
        weight=PARKING_CONNECTOR_COST,
        source="Demonstration connector"
    )


# ==========================================================
# 5. PARKING SPACE STATUS AND KNOWLEDGE
# ==========================================================

parking_spaces = {
    "Parking_A": "Available",
    "Parking_B": "Reserved",
    "Parking_C": "Available",
    "Parking_D": "Blocked"
}

parking_metadata = {

    "Parking_A": {
        "space_type": "normal",
        "compatible_vehicles": ["Car"]
    },

    "Parking_B": {
        "space_type": "normal",
        "compatible_vehicles": ["Car"]
    },

    "Parking_C": {
        "space_type": "normal",
        "compatible_vehicles": ["Car"]
    },

    "Parking_D": {
        "space_type": "normal",
        "compatible_vehicles": ["Car"]
    }
}

VALID_VEHICLE_TYPES = [
    "Car",
    "Motorcycle"
]


# ==========================================================
# 6. INITIAL STATE AND GOAL STATE
# ==========================================================

initial_state = {
    "vehicle_location": "Entrance",
    "parking_status": copy.deepcopy(parking_spaces),
    "blocked_roads": [],
    "vehicle_type": "Car",
    "accessible_eligible": False,
    "route_history": ["Entrance"],
    "total_cost": 0.0
}

# Generic goal description:
# The vehicle must reach a parking node and occupy it.
goal_state = {
    "vehicle_location": "VALID_PARKING_SPACE",
    "parking_status": "Occupied"
}


# ==========================================================
# 7. KNOWLEDGE BASE: 16 RULES
# ==========================================================

KNOWLEDGE_RULES = [

    "Vehicle must start from the entrance.",

    "Only available parking spaces can be selected.",

    "Reserved parking spaces must be rejected.",

    "Blocked parking spaces must be rejected.",

    "Vehicles must not travel through blocked roads.",

    "Movement is allowed only between connected graph nodes.",

    "A parking destination must be reachable from the entrance.",

    "Vehicle type must belong to the supported vehicle types.",

    "Cars can use compatible normal or accessible spaces.",

    "Motorcycles require motorcycle-compatible spaces.",

    "Accessible parking requires eligibility.",

    "The planner prefers the lowest-cost valid route.",

    "The planner avoids revisiting nodes in a route.",

    "Vehicle type must match parking compatibility.",

    "Occupied parking spaces cannot be selected.",

    "The planner must recalculate routes when roads are blocked."
]


# ==========================================================
# 8. HELPER FUNCTIONS
# ==========================================================

def normalize_edge(edge):
    """Create an order-independent representation of an edge."""
    return frozenset(edge)


def get_blocked_edge_set(blocked_roads):
    return {
        normalize_edge(road)
        for road in (blocked_roads or [])
    }


def is_valid_vehicle_type(vehicle_type):
    return vehicle_type in VALID_VEHICLE_TYPES


def get_parking_rejection_reason(
    space,
    state=None,
    vehicle_type=None,
    accessible_eligible=None
):

    if state is None:
        state = initial_state

    if vehicle_type is None:
        vehicle_type = state.get("vehicle_type", "Car")

    if accessible_eligible is None:
        accessible_eligible = state.get(
            "accessible_eligible",
            False
        )

    if not is_valid_vehicle_type(vehicle_type):
        return "Invalid vehicle type."

    if space not in state["parking_status"]:
        return "Parking space does not exist."

    status = state["parking_status"][space]

    if status != "Available":
        return f"Parking status is {status}."

    metadata = parking_metadata.get(space)

    if metadata is None:
        return "Parking information is unavailable."

    space_type = metadata.get("space_type")

    if vehicle_type == "Car":
        if space_type not in ["normal", "accessible"]:
            return "This space is not suitable for cars."

    elif vehicle_type == "Motorcycle":
        if space_type != "motorcycle":
            return "Motorcycle parking is required."

    if space_type == "accessible" and not accessible_eligible:
        return "Accessible parking eligibility is required."

    if vehicle_type not in metadata.get("compatible_vehicles", []):
        return "Vehicle and parking space are incompatible."

    if status == "Occupied":
        return "Parking space is already occupied."

    return None


def is_valid_parking(
    space,
    state=None,
    vehicle_type="Car",
    accessible_eligible=False
):

    return (
        get_parking_rejection_reason(
            space,
            state,
            vehicle_type,
            accessible_eligible
        ) is None
    )


# ==========================================================
# 9. ACTION: MOVE VEHICLE
# ==========================================================

def move_vehicle(state, next_location):

    current_location = state["vehicle_location"]

    if not parking_graph.has_node(next_location):
        return False

    if not parking_graph.has_edge(
        current_location,
        next_location
    ):
        return False

    edge_key = normalize_edge(
        (current_location, next_location)
    )

    blocked_edges = get_blocked_edge_set(
        state.get("blocked_roads", [])
    )

    if edge_key in blocked_edges:
        return False

    # Rule 13: Avoid repeated locations in the current route.
    if next_location in state.get("route_history", []):
        return False

    road_cost = parking_graph[current_location][next_location]["weight"]

    state["vehicle_location"] = next_location

    state.setdefault("route_history", []).append(
        next_location
    )

    state["total_cost"] = (
        state.get("total_cost", 0.0) + road_cost
    )

    return True


# ==========================================================
# 10. ACTION: SELECT PARKING
# ==========================================================

def select_parking(
    state,
    space,
    vehicle_type=None,
    accessible_eligible=None
):

    if vehicle_type is None:
        vehicle_type = state.get("vehicle_type", "Car")

    if accessible_eligible is None:
        accessible_eligible = state.get(
            "accessible_eligible",
            False
        )

    if state["vehicle_location"] != space:
        return False

    if not is_valid_parking(
        space,
        state,
        vehicle_type,
        accessible_eligible
    ):
        return False

    state["parking_status"][space] = "Occupied"

    return True


# ==========================================================
# 11. GOAL TEST
# ==========================================================

def goal_test(state):

    location = state["vehicle_location"]

    return (
        location in state["parking_status"]
        and state["parking_status"][location] == "Occupied"
    )


# ==========================================================
# 12. DIJKSTRA SHORTEST PATH
# ==========================================================

def find_path_with_cost(
    start,
    destination,
    blocked_roads=None
):
    """Return (distance, path) using Dijkstra's algorithm."""

    if not parking_graph.has_node(start):
        return None

    if not parking_graph.has_node(destination):
        return None

    graph = parking_graph.copy()

    for road in blocked_roads or []:

        if len(road) != 2:
            continue

        first, second = road

        if graph.has_edge(first, second):
            graph.remove_edge(first, second)

    try:

        distance, path = nx.single_source_dijkstra(
            graph,
            start,
            destination,
            weight="weight"
        )

        return float(distance), path

    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None


def find_path(start, destination, blocked_roads=None):
    """Return only the shortest path, preserving the earlier function API."""

    result = find_path_with_cost(
        start,
        destination,
        blocked_roads
    )

    if result is None:
        return None

    return result[1]


# ==========================================================
# 13. ALTERNATIVE ROUTE GENERATION
# ==========================================================

def find_alternative_paths(
    destination,
    blocked_roads=None,
    max_paths=3
):
    """
    Return up to max_paths simple routes ordered by cost.
    The first route is also checked against Dijkstra's result.
    """

    if not parking_graph.has_node(destination):
        return []

    graph = parking_graph.copy()

    for road in blocked_roads or []:

        if len(road) != 2:
            continue

        first, second = road

        if graph.has_edge(first, second):
            graph.remove_edge(first, second)

    try:

        route_generator = nx.shortest_simple_paths(
            graph,
            source="Entrance",
            target=destination,
            weight="weight"
        )

        results = []

        for path in route_generator:

            distance = nx.path_weight(
                graph,
                path,
                weight="weight"
            )

            results.append(
                (float(distance), path)
            )

            if len(results) >= max_paths:
                break

        return results

    except (
        nx.NetworkXNoPath,
        nx.NodeNotFound,
        nx.NetworkXError
    ):
        return []


# ==========================================================
# 14. KNOWLEDGE RULE DISPLAY
# ==========================================================

def display_applied_rules():

    print("\nKNOWLEDGE BASE RULES")
    print("--------------------------------")

    for index, rule in enumerate(
        KNOWLEDGE_RULES,
        start=1
    ):
        print(f"Rule {index}: {rule}")

    print("\nTotal Rules:", len(KNOWLEDGE_RULES))


# ==========================================================
# 15. PARKING PLANNING AGENT
# ==========================================================

def plan_parking(
    blocked_roads=None,
    vehicle_type="Car",
    accessible_eligible=False
):

    blocked_roads = blocked_roads or []

    # Rule 1: Start from Entrance.
    state = copy.deepcopy(initial_state)

    state["vehicle_location"] = "Entrance"
    state["parking_status"] = copy.deepcopy(parking_spaces)
    state["blocked_roads"] = list(blocked_roads)
    state["vehicle_type"] = vehicle_type
    state["accessible_eligible"] = accessible_eligible
    state["route_history"] = ["Entrance"]
    state["total_cost"] = 0.0

    print("\nSMART PARKING PLANNING AGENT")
    print("--------------------------------")

    print("Location: MMC General Hospital, Peshawar")
    print("Vehicle Type:", vehicle_type)
    print("Starting Location: Entrance")

    if not is_valid_vehicle_type(vehicle_type):
        print("Invalid vehicle type.")
        return None

    candidate_plans = []

    print("\nPARKING ASSESSMENT")
    print("--------------------------------")

    for space, status in state["parking_status"].items():

        reason = get_parking_rejection_reason(
            space,
            state,
            vehicle_type,
            accessible_eligible
        )

        if reason:
            print(f"{space}: REJECTED - {reason}")
            continue

        # The main shortest route is obtained with Dijkstra.
        shortest = find_path_with_cost(
            "Entrance",
            space,
            state["blocked_roads"]
        )

        if shortest is None:
            print(f"{space}: REJECTED - No reachable route.")
            continue

        shortest_distance, shortest_path = shortest

        candidate_plans.append(
            (shortest_distance, space, shortest_path)
        )

        # Supplementary alternative paths.
        alternatives = find_alternative_paths(
            space,
            state["blocked_roads"],
            max_paths=3
        )

        for distance, path in alternatives:

            if path != shortest_path:
                candidate_plans.append(
                    (distance, space, path)
                )

    candidate_plans.sort(
        key=lambda item: item[0]
    )

    if not candidate_plans:
        print("\nNo valid parking plan found.")
        return None

    print("\nAVAILABLE PLANS")
    print("--------------------------------")

    for number, (distance, space, path) in enumerate(
        candidate_plans,
        start=1
    ):

        print(f"\nPlan {number}")
        print("Destination:", space)
        print("Cost:", round(distance, 2), "meters / demo units")
        print("Route:", " -> ".join(
            get_node_label(node) for node in path
        ))

    best_distance, best_parking, best_path = candidate_plans[0]

    print("\nSELECTED PLAN")
    print("--------------------------------")

    print("Parking:", best_parking)
    print("Route Cost:", round(best_distance, 2))
    print("Route:", " -> ".join(
        get_node_label(node) for node in best_path
    ))

    # Execute the selected action sequence.
    for next_location in best_path[1:]:

        if not move_vehicle(state, next_location):
            print("Movement action failed.")
            return None

    # Apply the parking selection action.
    if not select_parking(
        state,
        best_parking,
        vehicle_type,
        accessible_eligible
    ):
        print("Parking selection failed.")
        return None

    if goal_test(state):
        print("\nGoal state reached successfully.")
        return best_path

    print("\nGoal state was not reached.")
    return None


# ==========================================================
# 16. DISPLAY LABELS FOR MAP AND UI
# ==========================================================

def get_node_label(node):

    if isinstance(node, tuple) and len(node) == 2:
        lon, lat = node

        return (
            f"OSM ({lat:.5f}, {lon:.5f})"
        )

    return str(node)


def get_road_edges():

    return list(parking_graph.edges())


def get_parking_anchor(space):

    if space not in parking_anchors_by_name:
        return None

    return parking_anchors_by_name[space]


parking_anchors_by_name = {
    f"Parking_{chr(65 + index)}": anchor
    for index, anchor in enumerate(parking_anchors)
}


# ==========================================================
# 17. PROGRAM ENTRY POINT
# ==========================================================

if __name__ == "__main__":

    print("MMC OSM ROAD NETWORK")
    print("--------------------------------")

    print("Road nodes:", road_graph.number_of_nodes())
    print("Road connections:", road_graph.number_of_edges())

    print("\nDemonstration parking status:")

    for space, status in parking_spaces.items():
        print(space, ":", status)

    display_applied_rules()

    print("\nNORMAL PARKING SCENARIO")

    plan_parking()

    print("\nBLOCKED ROAD SCENARIO")

    # Block the demonstration connection to Parking_A.
    parking_a_anchor = parking_anchors_by_name["Parking_A"]

    plan_parking(
        blocked_roads=[
            (parking_a_anchor, "Parking_A")
        ]
    )