"""
Inventory calculator module for StockLogic AI
Handles various inventory calculations like ROP, EOQ, Safety Stock
"""

from typing import Dict, Any, Optional
from pydantic import BaseModel
import math
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ROPRequest(BaseModel):
    demand: float  # Daily demand
    lead_time: float  # Lead time in days
    safety_stock: float = 0.0  # Safety stock
    demand_std_dev: Optional[float] = None  # Demand standard deviation
    service_level: float = 0.95  # Service level (default 95%)
    lead_time_std_dev: Optional[float] = None  # Lead time standard deviation

class EOQRequest(BaseModel):
    annual_demand: float  # Annual demand
    order_cost: float  # Cost per order
    holding_cost: float  # Holding cost per unit per year

class SafetyStockRequest(BaseModel):
    demand_std_dev: float  # Demand standard deviation
    lead_time: float  # Lead time in days
    service_level: float = 0.95  # Service level
    lead_time_std_dev: Optional[float] = None  # Lead time standard deviation

class CalculatorResponse(BaseModel):
    calculation_type: str
    result: float
    formula: str
    parameters: Dict[str, Any]
    explanation: str

class InventoryCalculator:
    def __init__(self):
        # Service level Z-scores
        self.service_levels = {
            0.90: 1.28,
            0.91: 1.34,
            0.92: 1.41,
            0.93: 1.48,
            0.94: 1.56,
            0.95: 1.65,
            0.96: 1.75,
            0.97: 1.88,
            0.98: 2.05,
            0.99: 2.33
        }
    
    def calculate_rop(self, request: ROPRequest) -> CalculatorResponse:
        """Calculate Reorder Point (ROP)"""
        try:
            # Basic ROP calculation
            basic_rop = request.demand * request.lead_time + request.safety_stock
            
            # Enhanced ROP with demand variability
            if request.demand_std_dev is not None:
                z_score = self._get_z_score(request.service_level)
                
                if request.lead_time_std_dev is not None:
                    # Include lead time variability
                    safety_stock_enhanced = z_score * request.demand_std_dev * math.sqrt(
                        request.lead_time + (request.lead_time_std_dev ** 2)
                    )
                else:
                    # Only demand variability
                    safety_stock_enhanced = z_score * request.demand_std_dev * math.sqrt(request.lead_time)
                
                enhanced_rop = request.demand * request.lead_time + safety_stock_enhanced
                
                return CalculatorResponse(
                    calculation_type="Reorder Point (Enhanced)",
                    result=round(enhanced_rop, 2),
                    formula="ROP = (Daily Demand × Lead Time) + (Z × σ × √Lead Time)",
                    parameters={
                        "daily_demand": request.demand,
                        "lead_time": request.lead_time,
                        "safety_stock": safety_stock_enhanced,
                        "demand_std_dev": request.demand_std_dev,
                        "service_level": request.service_level,
                        "z_score": z_score
                    },
                    explanation=f"Enhanced ROP accounts for demand variability. With {request.service_level*100:.0f}% service level, safety stock is {safety_stock_enhanced:.2f} units."
                )
            
            return CalculatorResponse(
                calculation_type="Reorder Point (Basic)",
                result=round(basic_rop, 2),
                formula="ROP = (Daily Demand × Lead Time) + Safety Stock",
                parameters={
                    "daily_demand": request.demand,
                    "lead_time": request.lead_time,
                    "safety_stock": request.safety_stock
                },
                explanation=f"Basic ROP calculation. Reorder when inventory reaches {basic_rop:.2f} units."
            )
            
        except Exception as e:
            logger.error(f"Error calculating ROP: {str(e)}")
            raise ValueError(f"ROP calculation failed: {str(e)}")
    
    def calculate_eoq(self, request: EOQRequest) -> CalculatorResponse:
        """Calculate Economic Order Quantity (EOQ)"""
        try:
            if request.order_cost <= 0 or request.holding_cost <= 0:
                raise ValueError("Order cost and holding cost must be positive")
            
            eoq = math.sqrt(2 * request.annual_demand * request.order_cost / request.holding_cost)
            
            # Calculate additional metrics
            orders_per_year = request.annual_demand / eoq
            total_ordering_cost = orders_per_year * request.order_cost
            total_holding_cost = (eoq / 2) * request.holding_cost
            total_cost = total_ordering_cost + total_holding_cost
            
            return CalculatorResponse(
                calculation_type="Economic Order Quantity",
                result=round(eoq, 2),
                formula="EOQ = √(2 × Annual Demand × Order Cost / Holding Cost)",
                parameters={
                    "annual_demand": request.annual_demand,
                    "order_cost": request.order_cost,
                    "holding_cost": request.holding_cost,
                    "orders_per_year": round(orders_per_year, 2),
                    "total_ordering_cost": round(total_ordering_cost, 2),
                    "total_holding_cost": round(total_holding_cost, 2),
                    "total_cost": round(total_cost, 2)
                },
                explanation=f"Optimal order quantity is {eoq:.2f} units, resulting in {orders_per_year:.1f} orders per year with total cost of ${total_cost:.2f}."
            )
            
        except Exception as e:
            logger.error(f"Error calculating EOQ: {str(e)}")
            raise ValueError(f"EOQ calculation failed: {str(e)}")
    
    def calculate_safety_stock(self, request: SafetyStockRequest) -> CalculatorResponse:
        """Calculate Safety Stock"""
        try:
            z_score = self._get_z_score(request.service_level)
            
            if request.lead_time_std_dev is not None:
                # Include lead time variability
                safety_stock = z_score * math.sqrt(
                    (request.demand_std_dev ** 2 * request.lead_time) + 
                    (request.lead_time_std_dev ** 2 * (request.demand ** 2))
                )
                formula = "SS = Z × √(σ² × LT + σ_LT² × D²)"
            else:
                # Only demand variability
                safety_stock = z_score * request.demand_std_dev * math.sqrt(request.lead_time)
                formula = "SS = Z × σ × √Lead Time"
            
            return CalculatorResponse(
                calculation_type="Safety Stock",
                result=round(safety_stock, 2),
                formula=formula,
                parameters={
                    "demand_std_dev": request.demand_std_dev,
                    "lead_time": request.lead_time,
                    "service_level": request.service_level,
                    "z_score": z_score,
                    "lead_time_std_dev": request.lead_time_std_dev
                },
                explanation=f"For {request.service_level*100:.0f}% service level, maintain {safety_stock:.2f} units of safety stock."
            )
            
        except Exception as e:
            logger.error(f"Error calculating safety stock: {str(e)}")
            raise ValueError(f"Safety stock calculation failed: {str(e)}")
    
    def calculate_inventory_turnover(self, cogs: float, average_inventory: float) -> CalculatorResponse:
        """Calculate Inventory Turnover Ratio"""
        try:
            if average_inventory <= 0:
                raise ValueError("Average inventory must be positive")
            
            turnover = cogs / average_inventory
            days_of_supply = 365 / turnover if turnover > 0 else 0
            
            return CalculatorResponse(
                calculation_type="Inventory Turnover",
                result=round(turnover, 2),
                formula="Inventory Turnover = COGS / Average Inventory",
                parameters={
                    "cogs": cogs,
                    "average_inventory": average_inventory,
                    "days_of_supply": round(days_of_supply, 1)
                },
                explanation=f"Inventory turns over {turnover:.2f} times per year, representing {days_of_supply:.1f} days of supply."
            )
            
        except Exception as e:
            logger.error(f"Error calculating inventory turnover: {str(e)}")
            raise ValueError(f"Inventory turnover calculation failed: {str(e)}")
    
    def _get_z_score(self, service_level: float) -> float:
        """Get Z-score for service level"""
        # Find closest service level
        closest_level = min(self.service_levels.keys(), 
                           key=lambda x: abs(x - service_level))
        return self.service_levels[closest_level]
    
    def get_calculation_summary(self, calculation_type: str) -> Dict[str, Any]:
        """Get summary of calculation formula and parameters"""
        summaries = {
            "rop": {
                "name": "Reorder Point",
                "formula": "ROP = (Daily Demand × Lead Time) + Safety Stock",
                "description": "Inventory level at which a new order should be placed",
                "parameters": ["daily_demand", "lead_time", "safety_stock", "demand_std_dev", "service_level"]
            },
            "eoq": {
                "name": "Economic Order Quantity",
                "formula": "EOQ = √(2 × Annual Demand × Order Cost / Holding Cost)",
                "description": "Optimal order quantity that minimizes total inventory costs",
                "parameters": ["annual_demand", "order_cost", "holding_cost"]
            },
            "safety_stock": {
                "name": "Safety Stock",
                "formula": "SS = Z × σ × √Lead Time",
                "description": "Extra inventory to protect against demand variability",
                "parameters": ["demand_std_dev", "lead_time", "service_level"]
            },
            "turnover": {
                "name": "Inventory Turnover",
                "formula": "Inventory Turnover = COGS / Average Inventory",
                "description": "How many times inventory is sold and replaced over a period",
                "parameters": ["cogs", "average_inventory"]
            }
        }
        
        return summaries.get(calculation_type.lower(), {})
