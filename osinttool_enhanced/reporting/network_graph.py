"""Network graph for relationship mapping"""

import json
from typing import Any, Dict, List, Optional, Set

try:
    import networkx as nx
except ImportError:
    nx = None


class NetworkGraph:
    """Build network graphs for entity relationships"""

    def __init__(self):
        if nx is None:
            self.graph = None
        else:
            self.graph = nx.Graph()

        self.nodes: List[Dict[str, Any]] = []
        self.edges: List[Dict[str, Any]] = []

    def add_node(self, node_id: str, node_type: str, **attributes) -> None:
        """Add a node to the graph"""

        node = {
            "id": node_id,
            "type": node_type,
            **attributes
        }

        self.nodes.append(node)

        if self.graph is not None:
            self.graph.add_node(node_id, type=node_type, **attributes)

    def add_edge(self, source: str, target: str, relationship: str, **attributes) -> None:
        """Add an edge between nodes"""

        edge = {
            "source": source,
            "target": target,
            "relationship": relationship,
            **attributes
        }

        self.edges.append(edge)

        if self.graph is not None:
            self.graph.add_edge(source, target, relationship=relationship, **attributes)

    def add_from_profile(self, profile: Dict[str, Any]) -> None:
        """Add nodes/edges from profile data"""

        platform = profile.get('platform', 'unknown')
        username = profile.get('username', profile.get('email', 'unknown'))

        node_id = f"{platform}:{username}"

        self.add_node(
            node_id,
            node_type="profile",
            platform=platform,
            username=username,
            name=profile.get('name'),
        )

    def connect_profiles(self, profile1_id: str, profile2_id: str, reason: str) -> None:
        """Connect two profiles"""

        self.add_edge(profile1_id, profile2_id, "related", reason=reason)

    def export_json(self, output_path: str) -> None:
        """Export graph to JSON"""

        graph_data = {
            "nodes": self.nodes,
            "edges": self.edges,
        }

        with open(output_path, 'w') as f:
            json.dump(graph_data, f, indent=2)

    def export_html(self, output_path: str) -> None:
        """Export graph to interactive HTML with vis.js"""

        nodes_json = json.dumps(self.nodes)
        edges_json = json.dumps(self.edges)

        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>OSINT Network Graph</title>
    <script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <style>
        #network {{
            width: 100%;
            height: 800px;
            border: 1px solid #ddd;
        }}
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; }}
        h1 {{ margin-bottom: 20px; }}
    </style>
</head>
<body>
    <h1>OSINT Network Graph</h1>
    <div id="network"></div>

    <script>
        var nodes = new vis.DataSet({nodes_json});
        var edges = new vis.DataSet({edges_json});

        var container = document.getElementById('network');
        var data = {{ nodes: nodes, edges: edges }};
        var options = {{
            nodes: {{
                shape: 'box',
                font: {{ size: 14 }},
                borderWidth: 2,
            }},
            edges: {{
                arrows: 'to',
                smooth: {{ type: 'cubicBezier' }},
            }},
            physics: {{
                stabilization: true,
                barnesHut: {{
                    gravitationalConstant: -2000,
                    springLength: 150,
                }},
            }},
        }};

        var network = new vis.Network(container, data, options);
    </script>
</body>
</html>"""

        with open(output_path, 'w') as f:
            f.write(html)

    def get_connected_components(self) -> List[List[str]]:
        """Get connected components (clusters)"""

        if self.graph is None or self.graph.number_of_nodes() == 0:
            return []

        return list(nx.connected_components(self.graph))

    def get_shortest_path(self, source: str, target: str) -> Optional[List[str]]:
        """Find shortest path between two nodes"""

        if self.graph is None:
            return None

        try:
            return nx.shortest_path(self.graph, source, target)
        except nx.NetworkXNoPath:
            return None
