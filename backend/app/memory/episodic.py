import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from app.memory.base import MemoryBase


class EpisodicMemory(MemoryBase):
    """
    Episodic Memory - Stores user preferences and session history.
    
    In production, this would be a database. For now, JSON file per user.
    """
    
    def __init__(self, user_id: str = "default"):
        self.user_id = user_id
        self.memory_file = Path(__file__).parent.parent.parent / "data" / f"memory_{user_id}.json"
        self.data = self._load()
    
    def _load(self) -> Dict:
        """Load memory from file, create default if not exists"""
        try:
            # Create data directory if it doesn't exist
            self.memory_file.parent.mkdir(parents=True, exist_ok=True)
            
            if self.memory_file.exists():
                with open(self.memory_file, 'r') as f:
                    data = json.load(f)
                    logging.info(f"Loaded episodic memory for user: {self.user_id}")
                    return data
            else:
                # Create default memory structure
                default_data = {
                    "user_id": self.user_id,
                    "preferences": {
                        "carbon_threshold": 0.25,
                        "roi_threshold": 0.18,
                        "renewable_weight": 0.40,
                        "currency_preference": "stable_peg",
                        "financing_split": "60/40"
                    },
                    "session_history": [],
                    "derived_constraints": []
                }
                # Save default to file
                with open(self.memory_file, 'w') as f:
                    json.dump(default_data, f, indent=2)
                logging.info(f"Created new episodic memory for user: {self.user_id}")
                return default_data
                
        except Exception as e:
            logging.error(f"Failed to load episodic memory: {e}")
            # Return in-memory default as fallback
            return {
                "user_id": self.user_id,
                "preferences": {
                    "carbon_threshold": 0.25,
                    "roi_threshold": 0.18,
                    "renewable_weight": 0.40,
                    "currency_preference": "stable_peg",
                    "financing_split": "60/40"
                },
                "session_history": [],
                "derived_constraints": []
            }
    
    def _save(self):
        """Save memory to file"""
        try:
            if self.data is not None:
                self.memory_file.parent.mkdir(parents=True, exist_ok=True)
                with open(self.memory_file, 'w') as f:
                    json.dump(self.data, f, indent=2)
        except Exception as e:
            logging.error(f"Failed to save episodic memory: {e}")
    
    def get_preferences(self) -> Dict[str, Any]:
        """Get user preferences"""
        if self.data is None:
            return {
                "carbon_threshold": 0.25,
                "roi_threshold": 0.18,
                "renewable_weight": 0.40,
                "currency_preference": "stable_peg",
                "financing_split": "60/40"
            }
        return self.data.get("preferences", {})
    
    def update_preferences(self, new_preferences: Dict[str, Any]):
        """Update user preferences"""
        if self.data is None:
            self.data = self._load()
        
        self.data["preferences"].update(new_preferences)
        self._save()
    
    def add_to_history(self, objective: str, verdict: str, score: float, report: Optional[Dict[str, Any]] = None, attempts: int = 1, conversation_id: str = ""):
        """Record a session"""
        if self.data is None:
            self.data = self._load()
        
        self.data["session_history"].append({
            "timestamp": datetime.now().isoformat(),
            "objective": objective,
            "verdict": verdict,
            "score": score,
            "attempts": attempts,
            "conversation_id": conversation_id,
            "report": report
        })
        
        # Keep last 20 sessions
        if len(self.data["session_history"]) > 20:
            self.data["session_history"] = self.data["session_history"][-20:]
        
        self._save()
    
    def get_read_books(self) -> list:
        """Get list of books user has read (for compatibility)"""
        return []
    
    def store(self, key: str, value: Any) -> bool:
        """Store arbitrary key-value"""
        if self.data is None:
            self.data = self._load()
        self.data[key] = value
        self._save()
        return True
    
    def retrieve(self, key: str) -> Optional[Any]:
        if self.data is None:
            return None
        return self.data.get(key)
    
    def update(self, key: str, value: Any) -> bool:
        return self.store(key, value)
    
    def delete(self, key: str) -> bool:
        if self.data is None:
            return False
        if key in self.data:
            del self.data[key]
            self._save()
            return True
        return False