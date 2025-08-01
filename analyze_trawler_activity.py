import os
import asyncio
import json
import pandas as pd
from gfwapiclient.client import Client
import re

async def analyze_trawler_activity():
    """
    Analyzes trawler activity in MPAs.
    """
    api_key = os.getenv("GFW_API_KEY")
    if not api_key:
        raise ValueError("GFW_API_KEY environment variable not set.")

    gfw_client = Client(access_token=api_key)

    # Load trawlers and MPAs data
    trawlers_df = pd.read_csv("trawlers.csv")
    print(f"Found {len(trawlers_df)} trawlers.")
    with open("mpas.json", "r") as f:
        mpas = json.load(f)

    mpa_ids = {mpa['id'] for mpa in mpas}

    for index, trawler in trawlers_df.iterrows():
        info_str = trawler['self_reported_info']

        # Extract vessel_id and ship_name using regex
        vessel_id_match = re.search(r"'id': '([^']*)'", info_str)
        ship_name_match = re.search(r"'ship_name': '([^']*)'", info_str)

        if vessel_id_match and ship_name_match:
            vessel_id = vessel_id_match.group(1)
            ship_name = ship_name_match.group(1)

            events_result = await gfw_client.events.get_all_events(
                datasets=["public-global-fishing-events:latest"],
                vessels=[vessel_id]
            )
            events = events_result.data()

            if not events:
                print(f"No fishing events found for trawler {ship_name} ({vessel_id})")
            else:
                for event in events:
                    if event.regions and event.regions.mpa:
                        for mpa in event.regions.mpa:
                            if mpa in mpa_ids:
                                print(f"Trawler {ship_name} ({vessel_id}) has a fishing event in MPA {mpa}")
        else:
            print(f"Could not parse self_reported_info for a trawler")


if __name__ == "__main__":
    asyncio.run(analyze_trawler_activity())
