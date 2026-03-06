"""
EquationForge Core - Equation Library
Manages a versioned library of discovered equations with tagging and search.
Storage: JSON file (default: ~/.equationforge/library.json)

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import json
import os
import tempfile
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from .equation import Equation


DEFAULT_LIBRARY_PATH = os.path.join(
    os.path.expanduser('~'), '.equationforge', 'library.json'
)

LIBRARY_SCHEMA_VERSION = "1.0"


def _ensure_library(library_path: str) -> None:
    """Create library file with empty structure if it doesn't exist."""
    os.makedirs(os.path.dirname(library_path), exist_ok=True)
    if not os.path.exists(library_path):
        _write_library({'schema_version': LIBRARY_SCHEMA_VERSION, 'equations': []}, library_path)


def _read_library(library_path: str) -> Dict:
    """Read the library JSON file."""
    _ensure_library(library_path)
    try:
        with open(library_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if 'equations' not in data:
            data['equations'] = []
        return data
    except json.JSONDecodeError as e:
        raise ValueError(f"Library file corrupted: {e}. Path: {library_path}")


def _write_library(data: Dict, library_path: str) -> None:
    """Write library atomically (write to temp, then rename)."""
    os.makedirs(os.path.dirname(library_path), exist_ok=True)
    dir_name = os.path.dirname(library_path)
    # Atomic write: write to temp file, then rename
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, library_path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        raise


def add(equation: Equation, library_path: str = None) -> str:
    """
    Add an equation to the library.

    Args:
        equation: Equation to store
        library_path: Path to library file (default: ~/.equationforge/library.json)

    Returns:
        The equation's ID (eq_id)
    """
    lib_path = library_path or DEFAULT_LIBRARY_PATH
    data = _read_library(lib_path)

    # Check for duplicate by eq_id
    existing_ids = {eq['eq_id'] for eq in data['equations']}
    if equation.eq_id in existing_ids:
        # Generate new ID to avoid collision
        equation.eq_id = str(uuid.uuid4())[:8]

    eq_dict = equation.to_dict()
    eq_dict['added_to_library'] = datetime.now().isoformat()
    data['equations'].append(eq_dict)
    data['updated_at'] = datetime.now().isoformat()

    _write_library(data, lib_path)
    return equation.eq_id


def get(eq_id: str, library_path: str = None) -> Optional[Equation]:
    """
    Retrieve an equation by ID.

    Args:
        eq_id: Equation ID to look up
        library_path: Path to library file

    Returns:
        Equation object or None if not found
    """
    lib_path = library_path or DEFAULT_LIBRARY_PATH
    data = _read_library(lib_path)

    for eq_dict in data['equations']:
        if eq_dict.get('eq_id') == eq_id:
            return Equation.from_dict(eq_dict)

    return None


def list_all(tag: str = None, equation_type: str = None,
             min_r2: float = None, library_path: str = None) -> List[Equation]:
    """
    List equations from the library with optional filtering.

    Args:
        tag: Filter by tag (partial match)
        equation_type: Filter by type (linear, polynomial, etc.)
        min_r2: Only return equations with R² >= this value
        library_path: Path to library file

    Returns:
        List of Equation objects sorted by R² descending
    """
    lib_path = library_path or DEFAULT_LIBRARY_PATH
    data = _read_library(lib_path)

    equations = []
    for eq_dict in data['equations']:
        eq = Equation.from_dict(eq_dict)

        # Apply filters
        if tag and not any(tag.lower() in t.lower() for t in eq.tags):
            continue
        if equation_type and eq.equation_type != equation_type:
            continue
        if min_r2 is not None and eq.metrics.r2 < min_r2:
            continue

        equations.append(eq)

    # Sort by R² descending (best first)
    equations.sort(
        key=lambda e: e.metrics.r2 if e.metrics.r2 == e.metrics.r2 else -1,
        reverse=True
    )
    return equations


def delete(eq_id: str, library_path: str = None) -> bool:
    """
    Delete an equation from the library.

    Args:
        eq_id: Equation ID to delete
        library_path: Path to library file

    Returns:
        True if deleted, False if not found
    """
    lib_path = library_path or DEFAULT_LIBRARY_PATH
    data = _read_library(lib_path)

    original_count = len(data['equations'])
    data['equations'] = [eq for eq in data['equations'] if eq.get('eq_id') != eq_id]

    if len(data['equations']) < original_count:
        data['updated_at'] = datetime.now().isoformat()
        _write_library(data, lib_path)
        return True

    return False


def update_tags(eq_id: str, tags: List[str], library_path: str = None) -> bool:
    """
    Update the tags on an existing equation.

    Args:
        eq_id: Equation ID
        tags: New tag list (replaces existing)
        library_path: Path to library file

    Returns:
        True if updated, False if not found
    """
    lib_path = library_path or DEFAULT_LIBRARY_PATH
    data = _read_library(lib_path)

    for eq_dict in data['equations']:
        if eq_dict.get('eq_id') == eq_id:
            eq_dict['tags'] = tags
            data['updated_at'] = datetime.now().isoformat()
            _write_library(data, lib_path)
            return True

    return False


def search(query: str, library_path: str = None) -> List[Equation]:
    """
    Search equations by name, expression, tags, or notes.

    Args:
        query: Search string (case-insensitive)
        library_path: Path to library file

    Returns:
        List of matching Equation objects
    """
    lib_path = library_path or DEFAULT_LIBRARY_PATH
    data = _read_library(lib_path)
    query_lower = query.lower()

    results = []
    for eq_dict in data['equations']:
        searchable = ' '.join([
            eq_dict.get('name', ''),
            eq_dict.get('expression', ''),
            eq_dict.get('notes', ''),
            ' '.join(eq_dict.get('tags', [])),
            eq_dict.get('equation_type', ''),
            ' '.join(eq_dict.get('features', [])),
        ]).lower()

        if query_lower in searchable:
            results.append(Equation.from_dict(eq_dict))

    return results


def export_to_file(filepath: str, tag: str = None,
                   library_path: str = None) -> int:
    """
    Export equations from library to a standalone JSON file.

    Args:
        filepath: Output file path
        tag: Only export equations with this tag
        library_path: Source library path

    Returns:
        Number of equations exported
    """
    equations = list_all(tag=tag, library_path=library_path)

    export_data = {
        'schema_version': LIBRARY_SCHEMA_VERSION,
        'exported_at': datetime.now().isoformat(),
        'tag_filter': tag,
        'equation_count': len(equations),
        'equations': [eq.to_dict() for eq in equations],
    }

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)

    return len(equations)


def get_stats(library_path: str = None) -> Dict:
    """
    Get statistics about the equation library.

    Returns:
        Dict with count, type breakdown, avg_r2, tags, etc.
    """
    lib_path = library_path or DEFAULT_LIBRARY_PATH
    data = _read_library(lib_path)

    equations = [Equation.from_dict(d) for d in data['equations']]

    type_counts: Dict[str, int] = {}
    all_tags: Dict[str, int] = {}
    r2_values = []

    for eq in equations:
        type_counts[eq.equation_type] = type_counts.get(eq.equation_type, 0) + 1
        for tag in eq.tags:
            all_tags[tag] = all_tags.get(tag, 0) + 1
        if eq.metrics.r2 == eq.metrics.r2:  # not NaN
            r2_values.append(eq.metrics.r2)

    avg_r2 = sum(r2_values) / len(r2_values) if r2_values else 0.0

    return {
        'total_equations': len(equations),
        'type_breakdown': type_counts,
        'tag_counts': dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)),
        'avg_r2': avg_r2,
        'best_r2': max(r2_values) if r2_values else 0.0,
        'library_path': lib_path,
        'schema_version': data.get('schema_version', 'unknown'),
    }
