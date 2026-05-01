import uuid
from datetime import datetime
from typing import Dict, Any, List


def generate_session_id() -> str:
    """Generate a unique session ID."""
    return str(uuid.uuid4())[:8]


def get_timestamp() -> str:
    """Get current timestamp in ISO format."""
    return datetime.utcnow().isoformat()


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to max length with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def sanitize_json_output(data: Dict[str, Any]) -> Dict[str, Any]:
    """Clean and sanitize JSON output for frontend consumption."""
    if isinstance(data, dict):
        return {k: sanitize_json_output(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_json_output(item) for item in data]
    elif isinstance(data, str):
        # Remove any potential harmful characters
        return data.replace('\x00', '')
    else:
        return data


def format_agent_log(agent_name: str, message: str, level: str = "info") -> str:
    """Format agent log message."""
    timestamp = datetime.utcnow().strftime("%H:%M:%S")
    return f"[{timestamp}] [{agent_name}] [{level.upper()}] {message}"


def validate_ivr_rules(flow_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Validate IVR flow against business rules."""
    issues = []
    nodes = flow_data.get('nodes', [])
    
    # Rule 1: Max 5 options per menu
    for node in nodes:
        if node.get('type') == 'menu':
            options = node.get('options') or []
            if len(options) > 5:
                issues.append({
                    "severity": "error",
                    "node_id": node.get('id'),
                    "message": f"Menu has {len(options)} options (max 5 allowed)",
                    "suggestion": "Consolidate or split into sub-menus"
                })
    
    # Rule 2: Max depth = 3 levels
    def get_depth(node_id: str, nodes_dict: Dict, visited: set = None, current_depth: int = 0) -> int:
        if visited is None:
            visited = set()
        if node_id in visited or current_depth > 5:  # Safety limit
            return current_depth
        visited.add(node_id)
        
        node = nodes_dict.get(node_id)
        if not node:
            return current_depth
        
        max_depth = current_depth
        options = node.get('options') or []
        for opt in options:
            next_id = opt.get('next_node')
            if next_id:
                depth = get_depth(next_id, nodes_dict, visited.copy(), current_depth + 1)
                max_depth = max(max_depth, depth)
        
        next_node = node.get('next_node')
        if next_node:
            depth = get_depth(next_node, nodes_dict, visited.copy(), current_depth + 1)
            max_depth = max(max_depth, depth)
        
        return max_depth
    
    nodes_dict = {n['id']: n for n in nodes}
    start_node = flow_data.get('start_node')
    if start_node:
        depth = get_depth(start_node, nodes_dict)
        if depth > 3:
            issues.append({
                "severity": "error",
                "message": f"IVR depth is {depth} levels (max 3 allowed)",
                "suggestion": "Flatten menu hierarchy or use jump-backs"
            })
    
    # Rule 3: Check for exit option
    has_exit = any(n.get('type') == 'exit' for n in nodes)
    if not has_exit:
        issues.append({
            "severity": "warning",
            "message": "No exit option found in flow",
            "suggestion": "Add an exit node for user to end call"
        })
    
    # Rule 4: Check for retry option
    has_retry = any(n.get('type') == 'retry' for n in nodes)
    if not has_retry:
        issues.append({
            "severity": "warning",
            "message": "No retry mechanism found",
            "suggestion": "Add retry nodes for invalid inputs"
        })
    
    return issues
