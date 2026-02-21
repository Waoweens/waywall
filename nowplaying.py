import asyncio
from dbus_next.aio import MessageBus
from dbus_next.constants import BusType, MessageType
from dbus_next.message import Message
from qasync import QEventLoop, asyncSlot

async def main():
	bus = await MessageBus().connect()

	await bus.call(
		Message(
			destination='org.freedesktop.DBus',
			path='/org/freedesktop/DBus',
			interface='org.freedesktop.DBus',
			member='AddMatch',
			signature='s',
			body=[(
				"type='signal',"
				"sender='org.mpris.MediaPlayer2.spotify',"
				"path='/org/mpris/MediaPlayer2'"
			)]
		)
	)

	def message_handler(msg):
		if msg.interface != 'org.freedesktop.DBus.Properties':
			return True
		
		if msg.member != 'PropertiesChanged':
			return True
		
		interface, changed, _invalidated = msg.body
		
		if interface != 'org.mpris.MediaPlayer2.Player':
			return True

		if 'Metadata' in changed:
			metadata = changed['Metadata'].value
			print(metadata)

			def get(key, default=None):
				return metadata.get(key).value if key in metadata else default

			title = get('xesam:title')
			artist = get('xesam:artist', [])
			album = get('xesam:album')
			length_us = get('mpris:length', 0)
			art_url = get('mpris:artUrl')

			print("Now playing:")
			print(" ", title)
			print(" ", ", ".join(artist))
			print(" ", album)
			print(" ", length_us / 1_000_000, "seconds")
			print(" ", art_url)

		return True

	bus.add_message_handler(message_handler)

	print("Listening for messages...")
	await asyncio.get_running_loop().create_future()

asyncio.run(main())
