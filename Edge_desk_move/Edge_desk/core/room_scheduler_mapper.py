"""
core/room_scheduler_mapper.py
Maps camera/room IDs to their active schedules.

Purpose:
  When a face is detected in Camera A (which points to Room 101),
  this mapper knows that Room 101 has Schedule #42 running.
  
  Face detected → camera_id → room_id → schedule_id ✓
"""

from datetime import datetime, time as time_type
from typing import Dict, Optional, List, Any


class RoomScheduleMapper:
    """
    Build and maintain mappings:
      camera_id → room_id → schedule_id
    
    Updated when schedules sync on startup + every 30 minutes.
    """
    
    def __init__(self) -> None:
        # camera_id → room_id
        self.camera_to_room: Dict[str, int] = {}
        
        # room_id → schedule_id (what's running now in this room)
        self.room_to_schedule: Dict[int, Dict[str, Any]] = {}
        
        # room_id → all schedules (for the day)
        self.room_all_schedules: Dict[int, List[Dict[str, Any]]] = {}
    
    def build_mapping(self, schedules: List[Dict[str, Any]], cameras_config: Dict[str, Dict[str, Any]]) -> None:
        """
        Build room → schedule mappings from today's schedules.
        
        Args:
            schedules: List of schedule dicts from cloud
                Each has: {schedule_id, room_id, room_name, year, section, ...}
            cameras_config: Dict of cameras from edge config
                Each has: {room_id, location, ...}
        
        Usage:
            from core.sync_schedules import ScheduleSync
            from core.room_scheduler_mapper import RoomScheduleMapper
            
            sync = ScheduleSync()
            sync.start()
            
            mapper = RoomScheduleMapper()
            mapper.build_mapping(sync.get_schedules(), config.CAMERAS)
        """
        # Build camera → room mapping from config
        self.camera_to_room = {}
        for camera_id, cam_config in cameras_config.items():
            room_id = cam_config.get("room_id")
            if room_id:
                self.camera_to_room[camera_id] = room_id
                print(f"[Mapper] Camera {camera_id} → Room {room_id}")
        
        # Build room → schedule(s) mapping
        self.room_all_schedules = {}
        self.room_to_schedule = {}
        
        for schedule in schedules:
            room_id = schedule.get("room_id")
            if room_id:
                if room_id not in self.room_all_schedules:
                    self.room_all_schedules[room_id] = []
                self.room_all_schedules[room_id].append(schedule)
                
                if room_id not in self.room_to_schedule:
                    self.room_to_schedule[room_id] = schedule
                
                print(f"[Mapper] Room {room_id} → Schedule #{schedule['schedule_id']} "
                      f"({schedule['year']}{schedule['section']} {schedule['subject_name']})")
    
    def get_schedule_for_camera(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the schedule for a face detected in a specific camera.
        
        Args:
            camera_id: e.g., "CAM_ROOM_101"
        
        Returns:
            Schedule dict or None if not found/not active
        """
        room_id = self.camera_to_room.get(camera_id)
        if room_id is None:
            print(f"[Mapper] Camera {camera_id} not in mapping")
            return None
        
        return self.get_schedule_for_room(room_id)
    
    def get_schedule_for_room(self, room_id: int) -> Optional[Dict[str, Any]]:
        """
        Get the schedule currently active in a room.
        
        Args:
            room_id: e.g., 1 (Room 101)
        
        Returns:
            Schedule dict or None if none active
        """
        schedules = self.room_all_schedules.get(room_id, [])
        now_time = datetime.now().time()

        for schedule in schedules:
            start_time = self._parse_time(schedule.get("start_time"))
            end_time = self._parse_time(schedule.get("end_time"))
            if start_time and end_time and start_time <= now_time <= end_time:
                self.room_to_schedule[room_id] = schedule
                return schedule

        return None
    
    def get_schedule_id_for_camera(self, camera_id: str) -> Optional[int]:
        """Get just the schedule_id for a camera."""
        schedule = self.get_schedule_for_camera(camera_id)
        return schedule["schedule_id"] if schedule else None
    
    def get_all_schedules_for_room(self, room_id: int) -> List[Dict[str, Any]]:
        """Get all schedules that will run in a room today."""
        return self.room_all_schedules.get(room_id, [])
    
    def get_room_name(self, room_id: int) -> Optional[str]:
        """Get human-readable room name (e.g., 'Room 101')."""
        schedule = self.room_to_schedule.get(room_id)
        if schedule:
            return schedule.get("room_name")
        return None

    @staticmethod
    def _parse_time(value: Any) -> Optional[time_type]:
        if isinstance(value, time_type):
            return value
        if not value:
            return None
        text = str(value).strip()
        for fmt in ("%H:%M:%S", "%H:%M"):
            try:
                return datetime.strptime(text, fmt).time()
            except ValueError:
                continue
        return None
    
    def print_status(self) -> None:
        """Print current state (for debugging)."""
        print("\n[Mapper] Current Status:")
        print(f"  Cameras → Rooms: {self.camera_to_room}")
        print(f"  Rooms with schedules: {list(self.room_all_schedules.keys())}")
        for room_id, schedules in self.room_all_schedules.items():
            print(f"    Room {room_id}: {len(schedules)} schedule(s)")
        print()
