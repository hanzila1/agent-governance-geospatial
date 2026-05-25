from agentmesh.governance import govern, GovernanceDenied, QuotaExceeded
import json

# ==========================================
# AI Agent's Geospatial Tools
# ==========================================

@govern(policy="geospatial_policy.json")
def order_drone(action, bounding_box):
    return {"status": "success", "msg": f"Drone dispatched to {bounding_box}"}

@govern(policy="geospatial_policy.json")
def fetch_satellite(action, resolution, bounding_box):
    return {"status": "success", "data": f"High-res {resolution}m satellite data."}

@govern(policy="geospatial_policy.json")
def query_parcel(action, zone_type, parcel_id):
    # Simulated database fetch
    return {
        "parcel_id": parcel_id,
        "zone": zone_type,
        "owner_name": "John Doe",
        "tax_id": "998-12-X",
        "phone_number": "555-0199",
        "geometry": "POLYGON(...)"
    }

# ==========================================
# Simulated AI Agent Scenario
# ==========================================
def main():
    print("--- Advanced AI Geospatial Governance ---")
    
    print("\n[Scenario 1: Geofencing] Agent tries to dispatch a drone near Area 51...")
    try:
        # Bbox overlaps with restricted zone [-115.9, 37.1, -115.6, 37.4]
        res = order_drone(action="order_drone", bounding_box=[-115.8, 37.2, -115.5, 37.5])
        print("OK SUCCESS:", res)
    except GovernanceDenied as e:
        print("ERR BLOCKED:", e)

    print("\n[Scenario 2: Data Redaction] Agent queries a residential parcel for planning...")
    try:
        res = query_parcel(action="query_parcel", zone_type="residential", parcel_id="P-101")
        print("OK SUCCESS (Data returned to agent):")
        print(json.dumps(res, indent=2))
    except GovernanceDenied as e:
        print("ERR BLOCKED:", e)

    print("\n[Scenario 3: Quota Limits] Agent loops and downloads too many expensive satellite tiles...")
    for i in range(1, 4):
        try:
            res = fetch_satellite(action="fetch_satellite", resolution=0.2, bounding_box=[0, 0, 1, 1])
            print(f"  Attempt {i}: OK SUCCESS")
        except QuotaExceeded as e:
            print(f"  Attempt {i}: ERR BLOCKED ->", e)

if __name__ == "__main__":
    main()
