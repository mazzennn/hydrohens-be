from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime, timedelta

def calculate_weekly_averages(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """ Calculate weekly averages for data. """
    grouped_data = defaultdict(lambda: defaultdict(lambda: {'total': 0, 'count': 0}))
    
    for entry in data:
        timestamp = datetime.fromisoformat(entry['timestamp'])
        week_start = timestamp - timedelta(days=timestamp.weekday())
        week_start_key = week_start.strftime('%Y-%m-%d')  # Key for each week
        
        for key_sensor in ['TDS', 'pH', 'turbidity', 'temperature']:
            value = entry.get(key_sensor)
            if value is not None:
                grouped_data[week_start_key][key_sensor]['total'] += value
                grouped_data[week_start_key][key_sensor]['count'] += 1

    weekly_averages = {}
    for week_start, sensors in grouped_data.items():
        weekly_averages[week_start] = {}
        for sensor, values in sensors.items():
            if values['count'] > 0:
                weekly_averages[week_start][sensor] = values['total'] / values['count']
            else:
                weekly_averages[week_start][sensor] = None

    return weekly_averages
  
  
def calculate_daily_averages(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """ Calculate daily averages for data. """
    grouped_data = defaultdict(lambda: defaultdict(lambda: {'total': 0, 'count': 0}))
    
    for entry in data:
        timestamp = datetime.fromisoformat(entry['timestamp'])
        day_key = timestamp.strftime('%Y-%m-%d')  # Key for each day
        
        for key_sensor in ['TDS', 'pH', 'turbidity', 'temperature']:
            value = entry.get(key_sensor)
            if value is not None:
                grouped_data[day_key][key_sensor]['total'] += value
                grouped_data[day_key][key_sensor]['count'] += 1

    daily_averages = {}
    for day, sensors in grouped_data.items():
        daily_averages[day] = {}
        for sensor, values in sensors.items():
            if values['count'] > 0:
                daily_averages[day][sensor] = values['total'] / values['count']
            else:
                daily_averages[day][sensor] = None

    return daily_averages


def calculate_hourly_averages(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """ Calculate hourly averages for data. """
    grouped_data = defaultdict(lambda: defaultdict(lambda: {'total': 0, 'count': 0}))
    
    for entry in data:
        timestamp = datetime.fromisoformat(entry['timestamp'])
        hour_key = timestamp.strftime('%Y-%m-%d %H:00')  # Key for each hour
        
        for key_sensor in ['TDS', 'pH', 'turbidity', 'temperature']:
            value = entry.get(key_sensor)
            if value is not None:
                grouped_data[hour_key][key_sensor]['total'] += value
                grouped_data[hour_key][key_sensor]['count'] += 1

    hourly_averages = {}
    for hour, sensors in grouped_data.items():
        hourly_averages[hour] = {}
        for sensor, values in sensors.items():
            if values['count'] > 0:
                hourly_averages[hour][sensor] = values['total'] / values['count']
            else:
                hourly_averages[hour][sensor] = None

    return hourly_averages