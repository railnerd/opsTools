from typing import Optional, Dict
from pydantic import BaseModel, Field

# Standard AAR Mechanical Designations and Friendly Descriptions
AAR_DESIGNATIONS: Dict[str, str] = {
    "XM": "Boxcar (General Service)",
    "XME": "Boxcar (Special Equipment / Damage-Free)",
    "RS": "Bunker Refrigerator Car",
    "RP": "Mechanical Refrigerator Car",
    "GS": "Gondola (Drop Bottom)",
    "GB": "Gondola (Solid Bottom)",
    "HM": "Hopper (Twin, Open Top)",
    "HT": "Hopper (Triple/Quad, Open Top)",
    "LO": "Covered Hopper",
    "TM": "Tank Car (General Service / Oil)",
    "TA": "Tank Car (Acid / Chemical)",
    "FM": "Flat Car (General Service)",
    "FD": "Flat Car (Depressed Center)",
    "FC": "Flat Car (Piggyback / TOFC)",
    "SM": "Stock Car (Single Deck)",
    "SF": "Stock Car (Double Deck)",
    "NE": "Caboose",
    "EF": "Diesel Freight Locomotive",
    "ES": "Diesel Switcher Locomotive",
    "SF_STEAM": "Steam Freight Locomotive",
}

# Color associations for AAR car types to give subtle header accents if desired
AAR_COLOR_CODES: Dict[str, str] = {
    "XM": "#78281F",   # Boxcar Red / Tuscan
    "XME": "#922B21",  # Dark Red
    "RS": "#D35400",   # PFE Orange / Reefer
    "RP": "#E67E22",   # Orange
    "GS": "#1B2631",   # Dark Slate / Black
    "GB": "#212F3D",   # Black
    "HM": "#17202A",   # Carbon Black
    "HT": "#17202A",   # Carbon Black
    "LO": "#566573",   # Light Gray
    "TM": "#154360",   # Deep Blue / Black
    "TA": "#1F618D",   # Tank Blue
    "FM": "#6E2C00",   # Wood Brown
    "FD": "#4A235A",   # Purple
    "FC": "#0B5345",   # Pine Green
    "SM": "#7D6608",   # Straw / Yellow Brown
    "SF": "#7D6608",   # Straw
    "NE": "#900C3F",   # Caboose Red
}


class Car(BaseModel):
    """
    Rolling stock car representation for Tony Thompson gaming-card-sized sleeves.
    """
    reporting_marks: str = Field(..., description="Initials, e.g. SP, PFE, ATSF, UP")
    car_number: str = Field(..., description="Road number, e.g. 94821")
    aar_type: str = Field("XM", description="AAR mechanical designation, e.g. XM, RS, TM")
    length: int = Field(40, description="Car length in feet, e.g. 40, 50")
    car_type_desc: Optional[str] = Field(None, description="Human friendly description, e.g. 40' Boxcar")
    color: Optional[str] = Field(None, description="Car color, e.g. Boxcar Red, PFE Orange, Black")
    notes: Optional[str] = Field(None, description="Distinguishing details: Double Door, Wood Sheathed, Blt 1947")
    home_road: Optional[str] = Field(None, description="Owning railroad, defaults to reporting marks")
    home_division: Optional[str] = Field(None, description="Home division or division track")
    empty_return_junction: Optional[str] = Field(None, description="Prototype return routing instructions")
    built_date: Optional[str] = Field(None, description="Built or rebuilt date, e.g. BLT 3-48")
    capacity_tons: Optional[int] = Field(50, description="Nominal capacity in tons")

    @property
    def full_designation(self) -> str:
        return f"{self.reporting_marks} {self.car_number}"

    @property
    def aar_description(self) -> str:
        if self.car_type_desc:
            return self.car_type_desc
        return AAR_DESIGNATIONS.get(self.aar_type, self.aar_type)

    @property
    def color_accent(self) -> str:
        return AAR_COLOR_CODES.get(self.aar_type, "#333333")
