from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from agent import CabinAgent, PackingAgent

app = FastAPI()
cabin_agent = CabinAgent()

class FoodItem(BaseModel):
    name: str
    expiry_date: str

class ClothingItem(BaseModel):
    person_name: str
    item_name: str

class ClothingList(BaseModel):
    person_name: str
    clothing_list: str

@app.get("/status")
def get_status():
    return cabin_agent.get_storage_status()

@app.get("/notifications", response_model=List[str])
def get_notifications():
    return cabin_agent.get_notifications()

@app.get("/packing_suggestions", response_model=str)
def get_packing_suggestions():
    return cabin_agent.packing_agent.get_packing_suggestions()

@app.post("/food", response_model=str)
def add_food(item: FoodItem):
    return cabin_agent.add_food_item(item.name, item.expiry_date)

@app.post("/clothing", response_model=str)
def add_clothing(item: ClothingItem):
    return cabin_agent.add_clothing_item(item.person_name, item.item_name)

@app.post("/clothing_list", response_model=str)
def add_clothing_list(item: ClothingList):
    return cabin_agent.add_clothing_list(item.person_name, item.clothing_list)
