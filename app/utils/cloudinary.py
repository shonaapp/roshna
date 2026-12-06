import cloudinary
import cloudinary.uploader

cloudinary.config(secure=True)


def upload_image(file, folder='roshna/listings'):
    result = cloudinary.uploader.upload(
        file,
        folder=folder,
        resource_type='image',
        transformation=[
            {'width': 1200, 'height': 1200, 'crop': 'limit'},
            {'quality': 'auto', 'fetch_format': 'auto'}
        ]
    )
    return result['secure_url']