import json
from datetime import datetime
from typing import List

class PackingAgent:
    def __init__(self, storage):
        self.storage = storage
        self.vital_items = {
            "vinter": ["ski", "skistaver", "vinterjakke", "ullundertøy"],
            "sommer": ["badebukse", "solkrem", "sommerhatt"],
            "vår": ["regnjakke", "gummistøvler"],
            "høst": ["regnjakke", "tykk genser"]
        }

    def get_season(self):
        month = datetime.today().month
        if month in [12, 1, 2]:
            return "vinter"
        elif month in [3, 4, 5]:
            return "vår"
        elif month in [6, 7, 8]:
            return "sommer"
        else:
            return "høst"

    def get_packing_suggestions(self) -> str:
        season = self.get_season()
        suggestions = [f"Her er pakkeforslag for {season}:"]

        # Suggest clothing based on season
        if season == "vinter":
            suggestions.append("Varme klær som ullundertøy, tykk genser og vinterjakke.")
        elif season == "sommer":
            suggestions.append("Lette klær som t-skjorter, shorts og badeutstyr.")
        elif season == "vår" or season == "høst":
            suggestions.append("Klær for varierende vær, som regnjakke og en genser.")

        # Check for vital items
        missing_items = []
        stored_equipment = [item['name'].lower() for item in self.storage.get('equipment', [])]
        
        for item in self.vital_items.get(season, []):
            if item.lower() not in stored_equipment:
                missing_items.append(item)

        if missing_items:
            suggestions.append("\nDere mangler følgende viktige ting på hytta:")
            for item in missing_items:
                suggestions.append(f"- {item.capitalize()}")
        else:
            suggestions.append("\nDet ser ut som dere har alt det viktigste utstyret for sesongen på hytta!")
            
        return "\n".join(suggestions)

class CabinAgent:
    def __init__(self, storage_file='storage.json'):
        self.storage_file = storage_file
        self.storage = self.load_storage()
        self.packing_agent = PackingAgent(self.storage)

    def load_storage(self):
        try:
            with open(self.storage_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {
                "clothes": {
                    "children": {},
                    "adults": {}
                },
                "food": {"dry_goods": []},
                "equipment": []
            }

    def save_storage(self):
        with open(self.storage_file, 'w', encoding='utf-8') as f:
            json.dump(self.storage, f, indent=2, ensure_ascii=False)

    def add_clothing_item(self, person_name: str, item_name: str):
        # Find the person in children or adults
        person_found = False
        for category in ['children', 'adults']:
            for person_id, data in self.storage.get('clothes', {}).get(category, {}).items():
                if data.get("name", "").lower() == person_name.lower():
                    if 'items' not in data:
                        data['items'] = []
                    data['items'].append({"name": item_name, "condition": "new"})
                    person_found = True
                    break
            if person_found:
                break
        
        if person_found:
            self.save_storage()
            return f"La til '{item_name}' for {person_name}."
        else:
            return f"Fant ikke personen '{person_name}'."

    def add_clothing_list(self, person_name: str, clothing_list: str):
        items = [item.strip() for item in clothing_list.strip().split('\n') if item.strip()]
        
        # Find the person and add items
        person_found = False
        for category in ['children', 'adults']:
            for person_id, data in self.storage.get('clothes', {}).get(category, {}).items():
                if data.get("name", "").lower() == person_name.lower():
                    if 'items' not in data:
                        data['items'] = []
                    
                    current_category = None
                    for item in items:
                        if item.endswith(':'):
                            current_category = item[:-1]
                        else:
                            # Remove numbering like "1 " from the start of the item
                            if len(item) > 2 and item[1] == ' ' and item[0].isdigit():
                                item = item[2:]
                            
                            item_obj = {"name": item, "condition": "new"}
                            if current_category:
                                item_obj["category"] = current_category
                            data['items'].append(item_obj)
                    
                    person_found = True
                    break
            if person_found:
                break

        if person_found:
            self.save_storage()
            return f"La til {len(items)} klesplagg for {person_name}."
        else:
            return f"Fant ikke personen '{person_name}'."

    def get_child_age(self, birth_year):
        today = datetime.today()
        return today.year - birth_year - ((today.month, today.day) < (1, 1))

    def get_notifications(self) -> List[str]:
        notifications = []
        notifications.extend(self.check_clothing_sizes())
        notifications.extend(self.check_food_expiry())
        return notifications

    def check_clothing_sizes(self) -> List[str]:
        today = datetime.today()
        notifications = []
        children = self.storage.get('clothes', {}).get('children', {})
        for child_id, data in children.items():
            birth_year = int(child_id.split('_')[1])
            child_name = data.get("name", f"barnet født i {birth_year}")
            
            if data.get('last_checked_size') is None or (today - datetime.strptime(data['last_checked_size'], '%Y-%m-%d')).days > 180:
                notifications.append(f"Det er på tide å sjekke klesstørrelsen til {child_name}.")
                data['last_checked_size'] = today.strftime('%Y-%m-%d')
        
        if notifications:
            self.save_storage()
        return notifications

    def check_food_expiry(self) -> List[str]:
        today = datetime.today().date()
        notifications = []
        for item in self.storage['food']['dry_goods']:
            if 'expiry_date' in item:
                try:
                    expiry_date = datetime.strptime(item['expiry_date'], '%Y-%m-%d').date()
                    days_left = (expiry_date - today).days
                    if 0 <= days_left <= 30:
                        notifications.append(f"VARSEL: '{item['name']}' går ut på dato om {days_left} dager.")
                    elif days_left < 0:
                        notifications.append(f"VARSEL: '{item['name']}' har gått ut på dato.")
                except (ValueError, TypeError):
                    notifications.append(f"FEIL: Ugyldig datoformat for '{item['name']}'. Bruk YYYY-MM-DD.")
        return notifications

    def add_food_item(self, name: str, expiry_date: str) -> str:
        try:
            datetime.strptime(expiry_date, '%Y-%m-%d')  # Validate date
            self.storage['food']['dry_goods'].append({"name": name, "expiry_date": expiry_date})
            self.save_storage()
            return f"'{name}' er lagt til i matlageret."
        except ValueError:
            return "Ugyldig datoformat. Prøv igjen med YYYY-MM-DD."

    def get_storage_status(self):
        return self.storage
