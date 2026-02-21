import io
import asyncio
import aiohttp
import threading
import dearpygui.dearpygui as dpg
import numpy as np
from uuid import uuid4
from dbus_next.aio import MessageBus
from dbus_next.message import Message
from PIL import Image

current_art_url = None

async def dbus_listener():
	bus = await MessageBus().connect()

	player_name = 'org.mpris.MediaPlayer2.spotify'
	player_path = '/org/mpris/MediaPlayer2'
	player_interface = 'org.mpris.MediaPlayer2.Player'
	properties_interface = 'org.freedesktop.DBus.Properties'

	# get current state on application start

	reply = await bus.call(
		Message(
			destination=player_name,
			path=player_path,
			interface=properties_interface,
			member='GetAll',
			signature='s',
			body=[player_interface]
		)
	)

	if reply.body:
		properties = reply.body[0]
		await handle_properties(properties)

	# listen for changes

	await bus.call(
		Message(
			destination='org.freedesktop.DBus',
			path='/org/freedesktop/DBus',
			interface='org.freedesktop.DBus',
			member='AddMatch',
			signature='s',
			body=[(
				f"type='signal',"
				f"sender='{player_name}',"
				f"path='{player_path}'"
			)]
		)
	)

	def message_handler(msg):
		print('Received message')
		if msg.interface != properties_interface:
			return True
		
		if msg.member != 'PropertiesChanged':
			return True
		
		interface, changed, _invalidated = msg.body
		
		if interface != 'org.mpris.MediaPlayer2.Player':
			return True

		asyncio.create_task(handle_properties(changed))

		return True

	bus.add_message_handler(message_handler)

	print('Listening for messages...')
	await asyncio.get_running_loop().create_future()

def start_dbus_listener():
	asyncio.run(dbus_listener())

async def update_artwork(url):
	async with aiohttp.ClientSession() as session:
		async with session.get(url) as resp:
			if resp.status == 200:
				art = await resp.read()

	image = Image.open(io.BytesIO(art)).convert('RGBA')
	image = image.resize((128, 128))
	data = np.array(image, dtype=np.float32) / 255.0

	dpg.set_value('track_art_texture', data.flatten().tolist())

async def handle_properties(properties):
	if 'Metadata' in properties:
		metadata = properties['Metadata'].value
		
		def get(key, default=None):
			return metadata.get(key).value if key in metadata else default
		title = get('xesam:title')
		artist = get('xesam:artist', [])
		album = get('xesam:album')
		art_url = get('mpris:artUrl')

		print('Now playing:')
		print(' ', title)
		print(' ', ', '.join(artist))
		print(' ', album)
		print(' ', art_url)

		dpg.set_value('track_title', title)
		dpg.set_value('track_artist', ', '.join(artist))
		dpg.set_value('track_album', album)

		global current_art_url
		if art_url and art_url != current_art_url:
			print("Using new artwork")
			current_art_url = art_url
			await update_artwork(art_url)

	if 'PlaybackStatus' in properties:
		status = properties['PlaybackStatus'].value
		print('Playback status:', status)

dpg.create_context()

with dpg.font_registry():
	default_font = dpg.add_font('/usr/share/fonts/ibm-plex-sans-fonts/IBMPlexSans-Regular.otf', 20)
	title_font = dpg.add_font('/usr/share/fonts/ibm-plex-sans-fonts/IBMPlexSans-Bold.otf', 25)

with dpg.texture_registry():
	dpg.add_dynamic_texture(128, 128, [0.0] * 128 * 128 * 4, tag='track_art_texture')

with dpg.theme() as text_spacing_theme:
	with dpg.theme_component(dpg.mvAll):
		dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 0, 0)

with dpg.window(tag='primary', label='Now Playing', no_resize=True):
	with dpg.group(horizontal=True):
		dpg.add_image('track_art_texture', tag='track_art', width=84, height=84)
		
		with dpg.group(tag='text_group'):
			title = dpg.add_text('Title:', tag='track_title')
			dpg.add_text('Artist:', tag='track_artist')
			dpg.add_text('Album:', tag='track_album')

	dpg.bind_font(default_font)
	dpg.bind_item_font(title, title_font)
	dpg.bind_item_theme('text_group', text_spacing_theme)
	

dpg.create_viewport(title='Now Playing', width=400, height=100)
dpg.set_viewport_min_width(0)
dpg.set_viewport_min_height(0)

dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window('primary', True)

threading.Thread(target=start_dbus_listener, daemon=True).start()

dpg.start_dearpygui()
dpg.destroy_context()