local waywall = require("waywall")
local helpers = require("waywall.helpers")
local create_floating = require("waywall-floating.floating")
local Scene = require("waywork.scene")
local Modes = require("waywork.modes")
local Processes = require("waywork.processes")
local Keys = require("waywork.keys")

local XDG_DATA_HOME = os.getenv("XDG_DATA_HOME") or (os.getenv("HOME") .. "/.local/share")
local XDG_CONFIG_HOME = os.getenv("XDG_CONFIG_HOME") or (os.getenv("HOME") .. "/.config")

-- paths
local paths = {
	java = "/usr/lib/jvm/java-21-openjdk/bin/java",
	python = "/usr/bin/python3",
	ninjabrain_bot = XDG_DATA_HOME .. "/mcsr/Ninjabrain-Bot-1.5.1.jar",
	nowplaying = XDG_CONFIG_HOME .. "/waywall/nowplaying.py",
	measuring_overlay = XDG_DATA_HOME .. "/mcsr/overlay_1440_30.png",
	background_image = XDG_DATA_HOME .. "/mcsr/background.png",
}

-- mouse sensitivity
local sensitivity = {
	normal = 6.34922775,
	tall = 0.42831511
}

-- waywall configuration
local config = {
	input = {
		-- XKB keymap options
		layout = "us",
		-- key/button remappings
		remaps = {},
		-- key repeat
		repeat_rate = 40,
		repeat_delay = 300,
		-- mouse options
		sensitivity = sensitivity.normal,
		confine_pointer = false
	},
	theme = {
		background_png = paths.background_image,
		ninb_anchor = "topright",
		ninb_opacity = 1
	}
}

-- floating
local floating = create_floating({
	show_floating = waywall.show_floating,
	sleep = waywall.sleep
})

-- scenes
local scene = Scene.SceneManager.new(waywall)

scene:register("thin_e", {
	kind = "mirror",
	options = {
		src = { x = 1, y = 37, w = 85, h = 9 },
		dst = { x = 1472, y = 747, w = 4 * 85, h = 4 * 9 }
	},
	groups = { "thin" }
})

scene:register("tall_e", {
	kind = "mirror",
	options = {
		src = { x = 0, y = 37, w = 85, h = 9 },
		dst = { x = 1472, y = 747, w = 4 * 85, h = 4 * 9 }
	},
	groups = { "tall" }
})

scene:register("tall_pie", {
	kind = "mirror",
	options = {
		src = { x = 54, y = 15967, w = 320, h = 320 },
		dst = { x = 1472, y = 801, w = 320, h = 320 }
	},
	groups = { "tall" }
})

scene:register("eye_measure", {
	kind = "mirror",
	options = {
		src = { x = 177, y = 7902, w = 30, h = 580 },
		dst = { x = 94, y = 470, w = 900, h = 500 },
	},
	groups = { "tall" }
})

scene:register("measuring_overlay", {
	kind = "image",
	path = paths.measuring_overlay,
	options = {
		dst = { x = 94, y = 470, w = 900, h = 500 }
	},
	groups = { "tall" }
})

-- modes
local mode = Modes.ModeManager.new(waywall)

mode:define("thin", {
	width = 384,
	height = 1440,
	on_enter = function()
		scene:enable_group("thin", true)
	end,
	on_exit = function()
		scene:enable_group("thin", false)
	end
})

mode:define("tall", {
	width = 384,
	height = 16384,
	toggle_guard = function()
		-- still allows F3+F4 gamemode switcher
		return not waywall.get_key("F3")
	end,
	on_enter = function()
		scene:enable_group("tall", true)
		waywall.set_sensitivity(sensitivity.tall)
	end,
	on_exit = function()
		scene:enable_group("tall", false)
		waywall.set_sensitivity(0)
	end
})

mode:define("wide", {
	width = 2560,
	height = 384
})

-- processes
local ensure_ninjabrain = Processes.ensure_java_jar(
	waywall,
	paths.java,
	paths.ninjabrain_bot,
	{ "-Dawt.useSystemAAFontSettings=on" }
)(paths.ninjabrain_bot)
local nowplaying = Processes.ensure_application(
	waywall,
	paths.python .. " " .. paths.nowplaying,
	{}
)("nowplaying")

-- keys
local actions = Keys.actions({
	["*-Alt_L"] = function()
		return mode:toggle("thin")
	end,
	["*-F4"] = function()
		nowplaying()
		floating.show()
		return mode:toggle("tall")
	end,
	["*-Shift-V"] = function()
		return mode:toggle("wide")
	end,
	["*-apostrophe"] = function()
		ensure_ninjabrain()
		floating.override_toggle()
	end
})
config.actions = actions

return config