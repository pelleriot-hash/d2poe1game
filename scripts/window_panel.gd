@tool
class_name WindowPanel
extends StyleBox
## The look shared by all game windows: a repeating background with a frame on top.
## Use scenes/window_panel.tres as the panel style of a PanelContainer.

@export var background: Texture2D
@export var frame: Texture2D
## How much of each corner of the frame image is kept as it is. The sides between repeat.
@export var corner := 64.0


func _draw(canvas_item: RID, rect: Rect2) -> void:
	RenderingServer.canvas_item_add_texture_rect(canvas_item, rect, background.get_rid(), true)
	RenderingServer.canvas_item_add_nine_patch(canvas_item, rect, Rect2(Vector2.ZERO, frame.get_size()),
			frame.get_rid(), Vector2.ONE * corner, Vector2.ONE * corner,
			RenderingServer.NINE_PATCH_TILE_FIT, RenderingServer.NINE_PATCH_TILE_FIT, false)
