import json
import csv
from datetime import datetime
from pathlib import Path


class HistoryManager:
    def __init__(self, history_file='validation_history.json', settings_file='settings.json'):

        self.history_file = Path(history_file)
        self.settings_file = Path(settings_file)
        self.history = []
        self.settings = {}
        self.load_history()
        self.load_settings()
    
    def add_validation(self, upc_code, is_valid, validation_sum):

        entry = {
            'upc': upc_code,
            'valid': is_valid,
            'sum': validation_sum,
            'timestamp': datetime.now().isoformat(),
            'date': datetime.now().strftime('%Y-%m-%d'),
            'time': datetime.now().strftime('%H:%M:%S')
        }
        self.history.insert(0, entry)
        if len(self.history) > 1000:
            self.history = self.history[:1000]
        
        self.save_history()
    
    def get_history(self, limit=None):

        if limit:
            return self.history[:limit]
        return self.history
    
    def clear_history(self):
        self.history = []
        self.save_history()
    
    def save_history(self):
        try:
            with open(self.history_file, 'w') as f:
                json.dump(self.history, f, indent=2)
        except Exception as e:
            print(f"Error saving history: {e}")
    
    def load_history(self):
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    self.history = json.load(f)
        except Exception as e:
            print(f"Error loading history: {e}")
            self.history = []
    
    def export_to_csv(self, filename):

        try:
            with open(filename, 'w', newline='') as f:
                if not self.history:
                    return
                
                fieldnames = ['UPC Code', 'Valid', 'Sum', 'Date', 'Time']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                
                writer.writeheader()
                for entry in self.history:
                    writer.writerow({
                        'UPC Code': entry['upc'],
                        'Valid': 'Yes' if entry['valid'] else 'No',
                        'Sum': entry['sum'],
                        'Date': entry['date'],
                        'Time': entry['time']
                    })
            return True
        except Exception as e:
            print(f"Error exporting to CSV: {e}")
            return False
    
    def import_from_csv(self, filename):

        upcs = []
        try:
            with open(filename, 'r') as f:
                reader = csv.reader(f)
                header = next(reader, None)
                
                for row in reader:
                    if row:
                        upc = row[0].strip()
                        if upc and upc.isdigit():
                            upcs.append(upc)
        except Exception as e:
            print(f"Error importing CSV: {e}")
        
        return upcs
    
    def export_batch_results(self, results, filename):

        try:
            with open(filename, 'w', newline='') as f:
                fieldnames = ['UPC Code', 'Valid', 'Sum', 'Message']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                
                writer.writeheader()
                for result in results:
                    writer.writerow({
                        'UPC Code': result['upc'],
                        'Valid': 'Yes' if result['valid'] else 'No',
                        'Sum': result['sum'],
                        'Message': result['message']
                    })
            return True
        except Exception as e:
            print(f"Error exporting batch results: {e}")
            return False
    
    def save_settings(self):
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")
    
    def load_settings(self):
        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r') as f:
                    self.settings = json.load(f)
            else:
                self.settings = {
                    'theme': 'light',
                    'camera_index': 0,
                    'save_path': str(Path.home() / 'Documents')
                }
        except Exception as e:
            print(f"Error loading settings: {e}")
            self.settings = {
                'theme': 'light',
                'camera_index': 0,
                'save_path': str(Path.home() / 'Documents')
            }
    
    def get_setting(self, key, default=None):

        return self.settings.get(key, default)
    
    def set_setting(self, key, value):

        self.settings[key] = value
        self.save_settings()
