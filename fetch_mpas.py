import os
import asyncio
import os
import asyncio
from gfwapiclient.client import Client

async def fetch_mpa_data():
    """
    Fetches MPA data from the Global Fishing Watch API.
    """
    api_key = os.getenv("GFW_API_KEY")
    if not api_key:
        raise ValueError("GFW_API_KEY environment variable not set.")

    gfw_client = Client(access_token=api_key)
    mpas_result = await gfw_client.references.get_mpa_regions()
    mpas = mpas_result.data()

    mpas_dict = [mpa.__dict__ for mpa in mpas]

    with open("mpas.json", "w") as f:
        import json
        json.dump(mpas_dict, f, indent=4)

    print(f"Successfully fetched and saved {len(mpas)} MPAs to mpas.json")

if __name__ == "__main__":
    asyncio.run(fetch_mpa_data())
