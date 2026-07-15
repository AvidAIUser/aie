import base64
import zlib
import gzip
import os
from dataclasses import dataclass
from typing import List, Dict, Tuple

GD_PATH = r"C:\Program Files (x86)\Steam\steamapps\common\Geometry Dash"

@dataclass
class LevelObject:
    id: int
    x: float
    y: float
    rotation: float
    flipped_h: bool
    flipped_v: bool
    groups: list[int]
    properties: dict[str, str]

@dataclass
class LevelData:
    name: str
    objects: List[LevelObject]
    metadata: Dict[str, str]

def decode_level_string(data: str) -> str:
    # URL-safe base64 decode
    data = data.replace("-", "+").replace("_", "/")
    # Add padding if necessary
    padding = len(data) % 4
    if padding > 0:
        data += "=" * (4 - padding)
    try:
        decoded_bytes = base64.b64decode(data)
    except Exception as e:
        return ""

    try:
        # Try gzip first
        decompressed_bytes = gzip.decompress(decoded_bytes)
        return decompressed_bytes.decode('utf-8', errors='ignore')
    except Exception:
        pass
        
    try:
        # Fall back to zlib
        decompressed_bytes = zlib.decompress(decoded_bytes, wbits=15+32)
        return decompressed_bytes.decode('utf-8', errors='ignore')
    except Exception:
        pass

    try:
        decompressed_bytes = zlib.decompress(decoded_bytes, wbits=-15)
        return decompressed_bytes.decode('utf-8', errors='ignore')
    except Exception:
        pass

    # If all fails, maybe it's not compressed
    return decoded_bytes.decode('utf-8', errors='ignore')

def parse_level_string(decoded: str) -> List[LevelObject]:
    objects_data = decoded.split(";")
    parsed_objects = []
    
    # Skip the first item as it's metadata (handled elsewhere or ignored here)
    for obj_str in objects_data[1:]:
        if not obj_str.strip():
            continue
            
        parts = obj_str.split(",")
        props = {}
        # Parse key-value pairs
        for i in range(0, len(parts) - 1, 2):
            props[parts[i]] = parts[i+1]
            
        if "1" not in props:
            continue
            
        obj_id = int(props["1"])
        x = float(props.get("2", 0))
        y = float(props.get("3", 0))
        flipped_h = props.get("4", "0") == "1"
        flipped_v = props.get("5", "0") == "1"
        rotation = float(props.get("6", 0))
        
        groups_str = props.get("57", "")
        groups = [int(g) for g in groups_str.split(".") if g] if groups_str else []
        
        parsed_objects.append(LevelObject(
            id=obj_id,
            x=x,
            y=y,
            rotation=rotation,
            flipped_h=flipped_h,
            flipped_v=flipped_v,
            groups=groups,
            properties=props
        ))
        
    return parsed_objects

def parse_metadata(decoded: str) -> dict:
    objects_data = decoded.split(";")
    metadata_props = {}
    if len(objects_data) > 0:
        parts = objects_data[0].split(",")
        for i in range(0, len(parts) - 1, 2):
            metadata_props[parts[i]] = parts[i+1]
    return metadata_props

def load_official_level(level_num: int) -> LevelData | None:
    levels_dir = os.path.join(GD_PATH, "Resources", "levels")
    file_path = os.path.join(levels_dir, f"{level_num}.txt")
    
    if not os.path.exists(file_path):
        return None
        
    with open(file_path, "r", encoding="utf-8") as f:
        data = f.read()
        
    # Extract the level string, it's usually inside <d><k>k4</k><s>...</s></d> or just plain base64 if it's the raw txt.
    # The official txt files are directly the base64 string or an XML structure?
    # Based on the research, they might be base64 strings directly in the Resources/levels directory, or XML. 
    # Let's check for <k>k4</k> pattern.
    level_string = data
    if "k4" in data:
        try:
            start = data.index("<k>k4</k><s>") + len("<k>k4</k><s>")
            end = data.index("</s>", start)
            level_string = data[start:end]
        except ValueError:
            pass
            
    decoded = decode_level_string(level_string)
    if not decoded:
        return LevelData(name=f"Level {level_num}", objects=[], metadata={})
        
    metadata = parse_metadata(decoded)
    objects = parse_level_string(decoded)
    
    names = {
        1: "Stereo Madness", 2: "Back on Track", 3: "Polargeist", 4: "Dry Out", 
        5: "Base After Base", 6: "Can't Let Go", 7: "Jumper", 8: "Time Machine", 
        9: "Cycles", 10: "xStep", 11: "Clutterfunk", 12: "Theory of Everything", 
        13: "Electroman Adventures", 14: "Clubstep", 15: "Electrodynamix", 
        16: "Hexagon Force", 17: "Blast Processing", 18: "Theory of Everything 2", 
        19: "Geometrical Dominator", 20: "Deadlocked", 21: "Fingerdash", 22: "Dash"
    }
    name = names.get(level_num, f"Level {level_num}")
    
    return LevelData(name=name, objects=objects, metadata=metadata)

def list_official_levels() -> List[Tuple[int, str]]:
    names = {
        1: "Stereo Madness", 2: "Back on Track", 3: "Polargeist", 4: "Dry Out", 
        5: "Base After Base", 6: "Can't Let Go", 7: "Jumper", 8: "Time Machine", 
        9: "Cycles", 10: "xStep", 11: "Clutterfunk", 12: "Theory of Everything", 
        13: "Electroman Adventures", 14: "Clubstep", 15: "Electrodynamix", 
        16: "Hexagon Force", 17: "Blast Processing", 18: "Theory of Everything 2", 
        19: "Geometrical Dominator", 20: "Deadlocked", 21: "Fingerdash", 22: "Dash"
    }
    return [(k, v) for k, v in names.items()]

def decode_save_file(filepath: str) -> str:
    if not os.path.exists(filepath):
        return ""
    with open(filepath, 'rb') as f:
        data = f.read()
    
    # XOR with 11
    decrypted = bytearray(b ^ 11 for b in data)
    
    # Base64 decode
    decrypted_str = decrypted.decode('utf-8', errors='ignore')
    decrypted_str = decrypted_str.replace("-", "+").replace("_", "/")
    
    padding = len(decrypted_str) % 4
    if padding > 0:
        decrypted_str += "=" * (4 - padding)
        
    try:
        decoded_bytes = base64.b64decode(decrypted_str)
    except Exception:
        return ""
        
    # Decompress
    try:
        return gzip.decompress(decoded_bytes).decode('utf-8', errors='ignore')
    except Exception:
        pass
        
    try:
        return zlib.decompress(decoded_bytes, wbits=15+32).decode('utf-8', errors='ignore')
    except Exception:
        pass
        
    try:
        return zlib.decompress(decoded_bytes, wbits=-15).decode('utf-8', errors='ignore')
    except Exception:
        pass
        
    return ""

def get_custom_levels_data() -> list[dict]:
    save_path = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'GeometryDash', 'CCLocalLevels.dat')
    xml_str = decode_save_file(save_path)
    if not xml_str:
        return []
        
    levels = []
    d_tags = xml_str.split("<d>")
    for tag in d_tags:
        if "<k>k4</k><s>" in tag and "<k>k2</k><s>" in tag:
            try:
                name_start = tag.index("<k>k2</k><s>") + 12
                name_end = tag.index("</s>", name_start)
                name = tag[name_start:name_end]
                
                string_start = tag.index("<k>k4</k><s>") + 12
                string_end = tag.index("</s>", string_start)
                level_string = tag[string_start:string_end]
                
                levels.append({"name": name, "string": level_string})
            except ValueError:
                pass
                
    return levels

def load_custom_level_by_index(index: int) -> LevelData | None:
    levels = get_custom_levels_data()
    if index < 0 or index >= len(levels):
        return None
        
    level_dict = levels[index]
    decoded = decode_level_string(level_dict["string"])
    if not decoded:
        return LevelData(name=level_dict["name"], objects=[], metadata={})
        
    metadata = parse_metadata(decoded)
    objects = parse_level_string(decoded)
    
    return LevelData(name=level_dict["name"], objects=objects, metadata=metadata)

def list_custom_levels() -> list[tuple[int, str]]:
    levels = get_custom_levels_data()
    return [(i, lvl["name"]) for i, lvl in enumerate(levels)]
