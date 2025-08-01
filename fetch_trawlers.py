import os
import asyncio
from gfwapiclient.client import Client

async def fetch_trawlers_data():
    """
    Fetches trawlers data from the Global Fishing Watch API.
    """
    api_key = os.getenv("GFW_API_KEY")
    if not api_key:
        raise ValueError("GFW_API_KEY environment variable not set.")

    gfw_client = Client(access_token=api_key)
    trawlers_result = await gfw_client.vessels.search_vessels(
        query="trawlers",
        datasets=["public-global-vessel-identity:latest"],
        includes=['OWNERSHIP']
    )
    trawlers_df = trawlers_result.df()

    trawlers_df.to_csv("trawlers.csv", index=False)

    print(f"Successfully fetched and saved {len(trawlers_df)} trawlers to trawlers.csv")

if __name__ == "__main__":
    asyncio.run(fetch_trawlers_data())
