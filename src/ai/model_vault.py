"""
Model Vault and Generational Snapshot Management System.
Handles saving, cataloging, loading, and switching AI neural network models across generations.
"""
import os
import json
import time
import shutil
import torch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS_DIR = os.path.join(BASE_DIR, "saved_models")
os.makedirs(MODELS_DIR, exist_ok=True)

CHAMPION_PATH = os.path.join(BASE_DIR, "best_ai_model.pth")
MANIFEST_PATH = os.path.join(MODELS_DIR, "manifest.json")

class ModelVault:
    @staticmethod
    def get_manifest():
        if os.path.exists(MANIFEST_PATH):
            try:
                with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    @staticmethod
    def save_manifest(manifest):
        try:
            with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2)
        except Exception as e:
            print(f"[ModelVault] Error writing manifest: {e}")

    @staticmethod
    def save_model(brain, car_model_id, generation, fitness, lap_time=None, custom_name=None, make_champion=True):
        """
        Saves a neural network model checkpoint with metadata to saved_models/
        and updates best_ai_model.pth.
        """
        os.makedirs(MODELS_DIR, exist_ok=True)
        
        if custom_name:
            filename = f"{custom_name}.pth" if not custom_name.endswith(".pth") else custom_name
        else:
            filename = f"champion_gen_{generation:02d}.pth"
            
        file_path = os.path.join(MODELS_DIR, filename)
        
        l_str = f" - {lap_time:.2f}s" if lap_time else ""
        meta = {
            "filename": filename,
            "generation": generation,
            "car_model_id": car_model_id,
            "fitness": float(fitness),
            "lap_time": float(lap_time) if lap_time is not None else None,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "display_name": f"Gen {generation} (Fit: {int(fitness):,}){l_str}",
            "is_champion": make_champion
        }
        
        # Save PyTorch checkpoint
        payload = {
            "state_dict": brain.state_dict(),
            **meta
        }
        torch.save(payload, file_path)
        
        # Update manifest
        manifest = ModelVault.get_manifest()
        manifest[filename] = meta
        if make_champion:
            manifest["__active_champion__"] = filename
            # Update is_champion flags
            for k, v in manifest.items():
                if isinstance(v, dict):
                    v["is_champion"] = (k == filename)
            # Copy to primary champion file
            torch.save(payload, CHAMPION_PATH)
            
        ModelVault.save_manifest(manifest)
        return meta

    @staticmethod
    def list_models():
        """
        Returns a sorted list of all available saved generation models with metadata,
        with the active champion placed at index 0.
        """
        manifest = ModelVault.get_manifest()
        active_champ_file = manifest.get("__active_champion__", None)
        models = []
        
        # Scan models dir for any .pth files
        if os.path.exists(MODELS_DIR):
            for fname in os.listdir(MODELS_DIR):
                if fname.endswith(".pth"):
                    if fname in manifest and isinstance(manifest[fname], dict):
                        m_data = dict(manifest[fname])
                        m_data["is_champion"] = (fname == active_champ_file)
                        models.append(m_data)
                    else:
                        # Extract metadata directly from checkpoint file
                        fpath = os.path.join(MODELS_DIR, fname)
                        try:
                            data = torch.load(fpath, map_location="cpu", weights_only=False)
                            if isinstance(data, dict):
                                gen = data.get("generation", 1)
                                fit = data.get("fitness", 0.0)
                                l_time = data.get("lap_time", None)
                                car_id = data.get("car_model_id", 1)
                                l_str = f" - {l_time:.2f}s" if l_time else ""
                                meta = {
                                    "filename": fname,
                                    "generation": gen,
                                    "car_model_id": car_id,
                                    "fitness": float(fit),
                                    "lap_time": l_time,
                                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(fpath))),
                                    "display_name": f"Gen {gen} (Fit: {int(fit):,}){l_str}",
                                    "is_champion": (fname == active_champ_file)
                                }
                                models.append(meta)
                                manifest[fname] = meta
                        except Exception:
                            pass
                            
        # Also check best_ai_model.pth if saved_models is empty
        if not models and os.path.exists(CHAMPION_PATH):
            try:
                data = torch.load(CHAMPION_PATH, map_location="cpu", weights_only=False)
                if isinstance(data, dict):
                    gen = data.get("generation", 1)
                    fit = data.get("fitness", 0.0)
                    l_time = data.get("lap_time", None)
                    car_id = data.get("car_model_id", 1)
                    l_str = f" - {l_time:.2f}s" if l_time else ""
                    models.append({
                        "filename": "best_ai_model.pth",
                        "generation": gen,
                        "car_model_id": car_id,
                        "fitness": float(fit),
                        "lap_time": l_time,
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "display_name": f"Gen {gen} (Fit: {int(fit):,}){l_str}",
                        "is_champion": True
                    })
            except Exception:
                pass
                
        ModelVault.save_manifest(manifest)
        
        # Sort: active champion first, then by generation descending
        models.sort(key=lambda m: (1 if m.get("is_champion", False) else 0, m.get("generation", 0), m.get("fitness", 0)), reverse=True)
        return models

    @staticmethod
    def load_model_by_filename(filename, brain):
        """Loads weights and returns metadata for a specific model."""
        fpath = os.path.join(MODELS_DIR, filename)
        if not os.path.exists(fpath):
            fpath = os.path.join(BASE_DIR, filename)
            
        if os.path.exists(fpath):
            meta = brain.load(fpath)
            return meta
        return None

    @staticmethod
    def load_champion_model(brain):
        """Loads the active champion model."""
        if os.path.exists(CHAMPION_PATH):
            meta = brain.load(CHAMPION_PATH)
            return meta
        return None
