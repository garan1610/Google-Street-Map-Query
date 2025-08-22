import requests
import googlemaps
import os
import pandas as pd
import random
import pyexiv2
from time import sleep

# Defining latitude and longitude ranges for Hanoi
lat_range = (20.34, 21.33)
long_range = (105.17, 106.02)


def pull_image(location: str , parent_folder: str, name: str, address: str) -> None:
    """Takes an location string as an input and save an image from google maps streetview api
    ------------------
    INPUT:
        location: str containing latitude and longitude in the form "lat, long"
        parent_folder: str containing reference to parent folder
        name: str containing ward name for image name
        address: str containing formated address
        ward: str containing name of the ward
    ------------------
    OUTPUT: 
        None, saves image to parent_folder/Data3
    ------------------
    """

    pic_base = 'https://maps.googleapis.com/maps/api/streetview?'

    for angle in [0, 45, 90, 135, 180, 225, 270, 315]:
        # define the params for the picture request
        pic_params = {'key': google_api_key,
                'location': location,
                'size': '640x640',
                "return_error_code": "true",
                "heading": str(angle),}

        #Requesting data
        pic_response = requests.get(pic_base, params=pic_params)
        if pic_response.status_code != 200:
            print(f"Error fetching image for {location}: {pic_response.status_code}")
            return

        # Count existing images with the same district name for ordering
        data_folder = os.path.join(parent_folder, "Images")
        if not os.path.exists(data_folder):
            os.makedirs(data_folder)
        existing_images = [f for f in os.listdir(data_folder) if f.startswith(name.strip() + "_") and f.endswith(".jpg")]
        
        image_number = len(existing_images) + 1

        image_name = name.strip() + "_" + str(image_number) + "_" + str(angle) + ".jpg"
        image_path = os.path.join(data_folder, image_name)
        
        with open(image_path, "wb") as file:
            file.write(pic_response.content)

        # Closing connection to API
        pic_response.close()


        lat, long = location.split(", ")
        add_meta_data_to_image(image_path,
                                    {"Xmp.dc.lat": lat,
                                    "Xmp.dc.lng": long,
                                    "Xmp.dc.address": address,
                                    'Xmp.dc.ward': name,})




def convert_long_lat_to_address(gmaps, location: tuple[float, float]) -> str:

    """Converts a latitude/longitude tuple into an address string, 
    returns string of the formated address
    ------------------
    INPUT:
        gmaps: Google maps object
        location: tuple containing latitude and longitude floats
    ------------------
    OUTPUT:
        formated address: string
    ------------------
    """

    # Look up an address with reverse geocoding
    reverse_geocode_result = gmaps.reverse_geocode(location)
    geocode_components = reverse_geocode_result[0]
    address = geocode_components['formatted_address']
    # ward = "Ward not found"

    # for comp in geocode_components["address_components"]:
    #     if "administrative_area_level_2" in comp["types"]:
    #         ward = comp["long_name"]
    #         break
    #     if "administrative_area_level_1" in comp["types"]:
    #         ward = comp["long_name"]
    #         break
    
    # print(f"Ward: {ward}, Address: {address}")
    return address


def query_random_location(gmaps, location: tuple[float, float], parent_folder: str, lat_long: list, ward: str, min_distance = 0.005) -> None:

    """
    Takes input coordinates, adds a random lat and long degree, and pulls an image from this location
    ------------------
    INPUT:
        gmaps: Google maps object
        location: tuple containing latitude and longitude floats
        parent_folder: str containing reference to parent folder
        lat_long: list containing all previously called coordinates
        count: int of the image number
        ward: str containing name of the ward
        min_distance: float containing minimum distance allowable between new old/new coordiantes
    ------------------
    OUTPUT:
        None
    """

    #One degree Latitude ~= 111 km
    random_multiplier = 0.005

    #Generates random value in range [-0.0005, 0.0005]
    random_lat = (random.random()-0.5) * random_multiplier
    random_long = (random.random()-0.5) * random_multiplier
    original_lat, original_long = list(location)[0], list(location)[1]

    #Calculating new latitude and longitude values
    new_lat, new_long = round(original_lat + random_lat,7), round(original_long + random_long,76)

    
    #Ensuring new coordinates sufficiently far from old oness
    while (round(new_lat,4), round(new_long,4)) in  guessed_coordinates or \
        not (lat_range[0] <= new_lat <= lat_range[1]) or \
        not (long_range[0] <= new_long <= long_range[1]):
        
        print('redo', [new_lat, new_long])
        random_lat = (random.random()-0.5) * random_multiplier
        random_long = (random.random()-0.5) * random_multiplier
        new_lat, new_long = round(original_lat + random_lat,7), round(original_long + random_long,7)

    guessed_coordinates.append((round(new_lat,4), round(new_long,4)))

    #Adding coordinate set to previously called list
    lat_long.append((round(new_lat, 5), round(new_long, 5)))

    new_location = "{}, {}".format(new_lat, new_long)

    
    # #Calling functions
    try:
        address = convert_long_lat_to_address(gmaps, (new_lat, new_long))
        pull_image(new_location, parent_folder, ward, address)
    except Exception as e:
        print(f"Error pulling image for {new_location}: {e}")


def query_multiple_locations(return_count, parent_folder, lat_long, df) -> None:
    """
    Takes input number of images to return, parent folder, and list of lat/long coordinates
    """

    wards: list[str] = df['Tên Phường/Xã mới'].unique().tolist()

    # Center of Hanoi coordinates
    location = (21.033333, 105.949998) 

    for ward in wards:

        row = df.loc[df["Tên Phường/Xã mới"] == ward]

        if not row.empty:
            lat = row.iloc[0]["lat"]
            lng = row.iloc[0]["lng"]
            location = (float(lat), float(lng))
            ward_name = ward.removeprefix("Phường").removeprefix("Xã").strip()

        for _ in range(return_count):
            query_random_location(gmaps, location, parent_folder, lat_long, str(ward_name))
            
        print(f"Completed {return_count} images for ward: {ward_name}")

def add_meta_data_to_image(image_path: str, metadata: dict) -> None:
    """
    Adds metadata to an image file.
    ------------------
    INPUT:
        image_path: str containing the path to the image file
        metadata: dict containing metadata to be added
    ------------------
    OUTPUT:
        None
    """
    with open(image_path, 'rb+') as f:
        with pyexiv2.ImageData(f.read()) as img:
            img.modify_xmp(metadata)
            # Empty the original file
            f.seek(0)
            f.truncate()
            # Get the bytes data of the image and save it to the file
            f.write(img.get_bytes())
    # img = pyexiv2.Image(image_path)
    # img.modify_xmp(metadata)
    # img.close()


def read_metadata_from_image(image_path: str) -> dict:
    """
    Reads metadata from an image file.
    ------------------
    INPUT:
        image_path: str containing the path to the image file
    ------------------
    OUTPUT:
        metadata: dict containing metadata read from the image
    """

    with open(image_path, 'rb') as f:
        with pyexiv2.ImageData(f.read()) as img:
            data = img.read_xmp()
    
    return data


def read_metadata_from_all_images(parent_folder: str) -> None:
    """
    Reads metadata from all images in the specified folder.
    ------------------
    INPUT:
        parent_folder: str containing the path to the folder containing images
    ------------------
    OUTPUT:
        None
    """
    for file in os.listdir(os.path.join(parent_folder, "Images")):
        if file.endswith(".jpg"):
            path = os.path.join(parent_folder, "Images", file)
            print(f"Processing file: {path}")
            try:
                metadata = read_metadata_from_image(path)
                print(f"Metadata for {file}: {metadata}")
            except Exception as e:
                print(f"Error reading metadata for {file}: {e}")

if __name__ == "__main__":
    #Storing latitude/longitude of pictures so we dont pull the same one twice
    lat_long = []
    # random.seed(4)
    parent_folder = r"E:\StreetViewData"
    google_api_key = open("api_key.txt", "r").read()
    gmaps = googlemaps.Client(key=google_api_key)
    guessed_coordinates = []



    df = pd.read_csv("./tphanoi_geocoded.csv")
    # Pulling random images
    query_multiple_locations(10, parent_folder, lat_long, df)

