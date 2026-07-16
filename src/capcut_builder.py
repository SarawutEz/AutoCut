"""
capcut_builder.py — Generate CapCut project files (draft_content.json)
Creates a complete CapCut project folder with properly structured JSON
that can be opened directly in CapCut Desktop.

Updated to match CapCut 8.x schema and register projects in root_meta_info.json.
"""
import json
import os
import shutil
import time
import uuid as uuid_lib

from .utils import generate_uuid, generate_material_id, microseconds, ensure_dir, get_timestamp


def _make_id():
    """Generate a CapCut-style UUID."""
    return str(uuid_lib.uuid4()).upper()


class CapCutProjectBuilder:
    """
    Builds a CapCut project folder with draft_content.json
    that reflects auto-cut speech segments.
    """

    def __init__(self, project_name="AutoCut Project", output_dir=None):
        """
        Initialize the CapCut project builder.
        
        Args:
            project_name: Name of the project (shown in CapCut)
            output_dir: Directory where the project folder will be created.
                        If None, uses the default CapCut projects directory.
        """
        self.project_name = project_name
        self.draft_id = _make_id()
        self.output_dir = output_dir

        if self.output_dir is None:
            from .utils import get_capcut_projects_dir
            self.output_dir = get_capcut_projects_dir()

    def build_project(self, video_path, speech_segments, video_info=None):
        """
        Build a complete CapCut project from speech segments.
        
        Args:
            video_path: Absolute path to the source video file
            speech_segments: List of (start_sec, end_sec) tuples
            video_info: Optional dict with video metadata (width, height, fps, duration, has_audio)
            
        Returns:
            Path to the created project folder
        """
        # Use project name as folder name (like CapCut does)
        folder_name = self.project_name.replace("/", "_").replace("\\", "_").replace(":", "_")
        project_dir = os.path.join(self.output_dir, folder_name)

        # If folder exists, append a number
        if os.path.exists(project_dir):
            i = 2
            while os.path.exists(f"{project_dir} ({i})"):
                i += 1
            project_dir = f"{project_dir} ({i})"
            folder_name = os.path.basename(project_dir)

        ensure_dir(project_dir)

        # Get video info if not provided
        if video_info is None:
            from .audio_analyzer import get_video_info
            video_info = get_video_info(video_path)

        # Normalize video path (use forward slashes like CapCut does)
        video_path_abs = os.path.abspath(video_path)
        video_path_capcut = video_path_abs.replace("\\", "/")

        now_us = int(time.time() * 1_000_000)

        # Build JSON content
        draft_content = self._build_draft_content(
            video_path_capcut, speech_segments, video_info
        )
        draft_meta = self._build_draft_meta(
            video_path_capcut, video_info, project_dir, now_us
        )

        # Write draft_content.json (compact, single line — like CapCut does)
        draft_content_path = os.path.join(project_dir, "draft_content.json")
        with open(draft_content_path, 'w', encoding='utf-8') as f:
            json.dump(draft_content, f, ensure_ascii=False, separators=(',', ':'))

        # Write draft_meta_info.json
        draft_meta_path = os.path.join(project_dir, "draft_meta_info.json")
        with open(draft_meta_path, 'w', encoding='utf-8') as f:
            json.dump(draft_meta, f, ensure_ascii=False, separators=(',', ':'))

        # Register project in root_meta_info.json
        self._register_project(
            video_info, project_dir, folder_name, now_us
        )

        return project_dir

    def _build_draft_content(self, video_path, speech_segments, video_info):
        """Build the main draft_content.json structure matching CapCut 8.x schema."""
        width = video_info.get('width', 1920)
        height = video_info.get('height', 1080)
        fps = video_info.get('fps', 30.0)
        has_audio = video_info.get('has_audio', True)
        video_duration_us = microseconds(video_info['duration'])

        # Generate material IDs
        video_material_id = _make_id()
        canvas_id = _make_id()
        sound_channel_mapping_id = _make_id()
        vocal_separation_id = _make_id()
        material_color_id = _make_id()
        placeholder_id = _make_id()

        # Build segments and collect speed IDs
        video_segments = []
        audio_segments = []  # CapCut doesn't use separate audio track for same-source video
        speed_materials = []
        timeline_pos = 0

        # Calculate total duration
        total_duration_us = sum(
            microseconds(end - start) for start, end in speech_segments
        )

        for i, (start, end) in enumerate(speech_segments):
            seg_duration_us = microseconds(end - start)
            source_start_us = microseconds(start)
            speed_id = _make_id()

            speed_materials.append({
                "curve_speed": None,
                "id": speed_id,
                "mode": 0,
                "speed": 1.0,
                "type": "speed"
            })

            # Extra material refs for each segment (matching real CapCut structure)
            extra_refs = [
                speed_id,
                placeholder_id,
                canvas_id,
                sound_channel_mapping_id,
                material_color_id,
                vocal_separation_id
            ]

            video_segment = {
                "caption_info": None,
                "cartoon": False,
                "clip": {
                    "alpha": 1.0,
                    "flip": {"horizontal": False, "vertical": False},
                    "rotation": 0.0,
                    "scale": {"x": 1.0, "y": 1.0},
                    "transform": {"x": 0.0, "y": 0.0}
                },
                "color_correct_alg_result": "",
                "common_keyframes": [],
                "desc": "",
                "digital_human_template_group_id": "",
                "enable_adjust": True,
                "enable_adjust_mask": False,
                "enable_color_correct_adjust": False,
                "enable_color_curves": True,
                "enable_color_match_adjust": False,
                "enable_color_wheels": True,
                "enable_hsl": False,
                "enable_hsl_curves": True,
                "enable_lut": True,
                "enable_mask_shadow": False,
                "enable_mask_stroke": False,
                "enable_smart_color_adjust": False,
                "enable_video_mask": True,
                "extra_material_refs": extra_refs,
                "group_id": "",
                "hdr_settings": {"intensity": 1.0, "mode": 1, "nits": 1000},
                "id": _make_id(),
                "intensifies_audio": False,
                "is_loop": False,
                "is_placeholder": False,
                "is_tone_modify": False,
                "keyframe_refs": [],
                "last_nonzero_volume": 1.0,
                "lyric_keyframes": None,
                "material_id": video_material_id,
                "raw_segment_id": "",
                "render_index": 0,
                "render_timerange": {"duration": 0, "start": 0},
                "responsive_layout": {
                    "enable": False,
                    "horizontal_pos_layout": 0,
                    "size_layout": 0,
                    "target_follow": "",
                    "vertical_pos_layout": 0
                },
                "reverse": False,
                "source": "segmentsourcenormal",
                "source_timerange": {
                    "duration": seg_duration_us,
                    "start": source_start_us
                },
                "speed": 1.0,
                "state": 0,
                "target_timerange": {
                    "duration": seg_duration_us,
                    "start": timeline_pos
                },
                "template_id": "",
                "template_scene": "default",
                "track_attribute": 0,
                "track_render_index": 0,
                "uniform_scale": {"on": True, "value": 1.0},
                "visible": True,
                "volume": 1.0
            }
            video_segments.append(video_segment)
            timeline_pos += seg_duration_us

        # Video track
        video_track = {
            "attribute": 0,
            "flag": 0,
            "id": _make_id(),
            "is_default_name": True,
            "name": "",
            "segments": video_segments,
            "type": "video"
        }
        tracks = [video_track]

        # Video material (matching real CapCut 8.x schema)
        video_material = {
            "aigc_history_id": "",
            "aigc_item_id": "",
            "aigc_type": "none",
            "audio_fade": None,
            "beauty_body_auto_preset": None,
            "beauty_body_preset_id": "",
            "beauty_face_auto_preset": {
                "name": "", "preset_id": "", "rate_map": "", "scene": ""
            },
            "beauty_face_auto_preset_infos": [],
            "beauty_face_preset_infos": [],
            "cartoon_path": "",
            "category_id": "",
            "category_name": "local",
            "check_flag": 62978047,
            "content_feature_info": None,
            "corner_pin": None,
            "crop": {
                "lower_left_x": 0.0, "lower_left_y": 1.0,
                "lower_right_x": 1.0, "lower_right_y": 1.0,
                "upper_left_x": 0.0, "upper_left_y": 0.0,
                "upper_right_x": 1.0, "upper_right_y": 0.0
            },
            "crop_ratio": "free",
            "crop_scale": 1.0,
            "duration": video_duration_us,
            "extra_type_option": 0,
            "formula_id": "",
            "freeze": None,
            "has_audio": has_audio,
            "has_sound_separated": False,
            "height": height,
            "id": video_material_id,
            "intensifies_audio_path": "",
            "intensifies_path": "",
            "is_ai_generate_content": False,
            "is_copyright": False,
            "is_text_edit_overdub": False,
            "is_unified_beauty_mode": False,
            "live_photo_cover_path": "",
            "live_photo_timestamp": -1,
            "local_id": "",
            "local_material_from": "",
            "local_material_id": str(uuid_lib.uuid4()),
            "material_id": "",
            "material_name": os.path.basename(video_path),
            "material_url": "",
            "matting": {
                "custom_matting_id": "",
                "enable_matting_stroke": False,
                "expansion": 0,
                "feather": 0,
                "flag": 0,
                "has_use_quick_brush": False,
                "has_use_quick_eraser": False,
                "interactiveTime": [],
                "path": "",
                "reverse": False,
                "strokes": []
            },
            "media_path": "",
            "multi_camera_info": None,
            "object_locked": None,
            "origin_material_id": "",
            "path": video_path,
            "picture_from": "none",
            "picture_set_category_id": "",
            "picture_set_category_name": "",
            "request_id": "",
            "reverse_intensifies_path": "",
            "reverse_path": "",
            "smart_match_info": None,
            "smart_motion": None,
            "source": 0,
            "source_platform": 0,
            "stable": {
                "matrix_path": "",
                "stable_level": 0,
                "time_range": {"duration": 0, "start": 0}
            },
            "surface_trackings": [],
            "team_id": "",
            "type": "video",
            "video_algorithm": {
                "ai_background_configs": [],
                "ai_expression_driven": None,
                "ai_in_painting_config": [],
                "ai_motion_driven": None,
                "aigc_generate": None,
                "aigc_generate_list": [],
                "algorithms": [],
                "complement_frame_config": None,
                "deflicker": None,
                "gameplay_configs": [],
                "image_interpretation": None,
                "motion_blur_config": None,
                "mouth_shape_driver": None,
                "noise_reduction": None,
                "path": "",
                "quality_enhance": None,
                "skip_algorithm_index": [],
                "smart_complement_frame": None,
                "story_video_modify_video_config": {
                    "is_overwrite_last_video": False,
                    "task_id": "",
                    "tracker_task_id": ""
                },
                "super_resolution": None,
                "time_range": None
            },
            "video_mask_shadow": {
                "alpha": 0.0, "angle": 0.0, "blur": 0.0,
                "color": "", "distance": 0.0, "path": "", "resource_id": ""
            },
            "video_mask_stroke": {
                "alpha": 0.0, "color": "", "distance": 0.0,
                "horizontal_shift": 0.0, "path": "", "resource_id": "",
                "size": 0.0, "texture": 0.0, "type": "", "vertical_shift": 0.0
            },
            "width": width
        }

        # Canvas material
        canvas_material = {
            "album_image": "",
            "blur": 0.0,
            "color": "",
            "id": canvas_id,
            "image": "",
            "image_id": "",
            "image_name": "",
            "source_platform": 0,
            "team_id": "",
            "type": "canvas_color"
        }

        # Sound channel mapping
        scm = {
            "audio_channel_mapping": 0,
            "id": sound_channel_mapping_id,
            "is_config_open": False,
            "type": "none"
        }

        # Vocal separation
        vocal_sep = {
            "choice": 0,
            "enter_from": "",
            "final_algorithm": "",
            "id": vocal_separation_id,
            "production_path": "",
            "removed_sounds": [],
            "time_range": None,
            "type": "vocal_separation"
        }

        # Material color
        mat_color = {
            "gradient_angle": 90.0,
            "gradient_colors": [],
            "gradient_percents": [],
            "height": 0.0,
            "id": material_color_id,
            "is_color_clip": False,
            "is_gradient": False,
            "solid_color": "",
            "width": 0.0
        }

        # Placeholder info
        placeholder_info = {
            "error_path": "",
            "error_text": "",
            "id": placeholder_id,
            "meta_type": "none",
            "res_path": "",
            "res_text": "",
            "type": "placeholder_info"
        }

        # Platform info
        platform_info = {
            "app_id": 359289,
            "app_source": "cc",
            "app_version": "8.0.1",
            "device_id": "",
            "hard_disk_id": "",
            "mac_address": "",
            "os": "windows",
            "os_version": "10.0.26200"
        }

        # Determine canvas size
        if height > width:
            canvas_width = 1080
            canvas_height = 1920
        else:
            canvas_width = width
            canvas_height = height

        # Full draft_content
        draft_content = {
            "canvas_config": {
                "background": None,
                "height": canvas_height,
                "ratio": "original",
                "width": canvas_width
            },
            "color_space": -1,
            "config": {
                "adjust_max_index": 1,
                "attachment_info": [],
                "combination_max_index": 1,
                "export_range": None,
                "extract_audio_last_index": 1,
                "lyrics_recognition_id": "",
                "lyrics_sync": True,
                "lyrics_taskinfo": [],
                "maintrack_adsorb": True,
                "material_save_mode": 0,
                "multi_language_current": "none",
                "multi_language_list": [],
                "multi_language_main": "none",
                "multi_language_mode": "none",
                "original_sound_last_index": 1,
                "record_audio_last_index": 1,
                "sticker_max_index": 1,
                "subtitle_keywords_config": None,
                "subtitle_recognition_id": "",
                "subtitle_sync": True,
                "subtitle_taskinfo": [],
                "system_font_list": [],
                "use_float_render": False,
                "video_mute": False,
                "zoom_info_params": None
            },
            "cover": None,
            "create_time": 0,
            "draft_type": "video",
            "duration": total_duration_us,
            "extra_info": None,
            "fps": float(fps),
            "free_render_index_mode_on": False,
            "group_container": None,
            "id": self.draft_id,
            "is_drop_frame_timecode": False,
            "keyframe_graph_list": [],
            "keyframes": {
                "adjusts": [], "audios": [], "effects": [],
                "filters": [], "handwrites": [], "stickers": [],
                "texts": [], "videos": []
            },
            "last_modified_platform": platform_info,
            "materials": {
                "ai_translates": [],
                "audio_balances": [],
                "audio_effects": [],
                "audio_fades": [],
                "audio_pannings": [],
                "audio_pitch_shifts": [],
                "audio_track_indexes": [],
                "audios": [],
                "beats": [],
                "canvases": [canvas_material],
                "chromas": [],
                "color_curves": [],
                "common_mask": [],
                "digital_human_model_dressing": [],
                "digital_humans": [],
                "drafts": [],
                "effects": [],
                "flowers": [],
                "green_screens": [],
                "handwrites": [],
                "hsl": [],
                "hsl_curves": [],
                "images": [],
                "log_color_wheels": [],
                "loudnesses": [],
                "manual_beautys": [],
                "manual_deformations": [],
                "material_animations": [],
                "material_colors": [mat_color],
                "multi_language_refs": [],
                "placeholder_infos": [placeholder_info],
                "placeholders": [],
                "plugin_effects": [],
                "primary_color_wheels": [],
                "realtime_denoises": [],
                "shapes": [],
                "smart_crops": [],
                "smart_relights": [],
                "sound_channel_mappings": [scm],
                "speeds": speed_materials,
                "stickers": [],
                "tail_leaders": [],
                "text_templates": [],
                "texts": [],
                "time_marks": [],
                "transitions": [],
                "video_effects": [],
                "video_radius": [],
                "video_shadows": [],
                "video_strokes": [],
                "video_trackings": [],
                "videos": [video_material],
                "vocal_beautifys": [],
                "vocal_separations": [vocal_sep]
            },
            "mutable_config": None,
            "name": "",
            "new_version": "157.0.0",
            "path": "",
            "platform": platform_info,
            "relationships": [],
            "render_index_track_mode_on": True,
            "retouch_cover": None,
            "source": "default",
            "static_cover_image_path": "",
            "time_marks": None,
            "tracks": tracks,
            "update_time": 0,
            "version": 360000
        }

        return draft_content

    def _build_draft_meta(self, video_path, video_info, project_dir, now_us):
        """Build the draft_meta_info.json matching real CapCut 8.x format."""
        video_duration_us = microseconds(video_info['duration'])
        project_dir_capcut = project_dir.replace("\\", "/")
        root_path = os.path.dirname(project_dir).replace("\\", "/")
        file_name = os.path.basename(video_path)

        return {
            "cloud_draft_cover": False,
            "cloud_draft_sync": False,
            "cloud_package_completed_time": "",
            "draft_cloud_capcut_purchase_info": "",
            "draft_cloud_last_action_download": False,
            "draft_cloud_package_type": "",
            "draft_cloud_purchase_info": "",
            "draft_cloud_template_id": "",
            "draft_cloud_tutorial_info": "",
            "draft_cloud_videocut_purchase_info": "",
            "draft_cover": "",
            "draft_deeplink_url": "",
            "draft_enterprise_info": {
                "draft_enterprise_extra": "",
                "draft_enterprise_id": "",
                "draft_enterprise_name": "",
                "enterprise_material": []
            },
            "draft_fold_path": project_dir_capcut,
            "draft_id": self.draft_id,
            "draft_is_ae_produce": False,
            "draft_is_ai_packaging_used": False,
            "draft_is_ai_shorts": False,
            "draft_is_ai_translate": False,
            "draft_is_article_video_draft": False,
            "draft_is_cloud_temp_draft": False,
            "draft_is_from_deeplink": "false",
            "draft_is_invisible": False,
            "draft_is_web_article_video": False,
            "draft_materials": [
                {
                    "type": 0,
                    "value": [{
                        "ai_group_type": "",
                        "create_time": int(time.time()),
                        "duration": microseconds(video_info['duration']),
                        "extra_info": file_name,
                        "file_Path": video_path,
                        "height": video_info.get('height', 1080),
                        "id": str(uuid_lib.uuid4()),
                        "import_time": int(time.time()),
                        "import_time_ms": now_us,
                        "item_source": 1,
                        "md5": "",
                        "metetype": "video",
                        "roughcut_time_range": {
                            "duration": microseconds(video_info['duration']),
                            "start": 0
                        },
                        "sub_time_range": {"duration": -1, "start": -1},
                        "type": 0,
                        "width": video_info.get('width', 1920)
                    }]
                },
                {"type": 1, "value": []},
                {"type": 2, "value": []},
                {"type": 3, "value": []},
                {"type": 6, "value": []},
                {"type": 7, "value": []},
                {"type": 8, "value": []}
            ],
            "draft_materials_copied_info": [],
            "draft_name": self.project_name,
            "draft_need_rename_folder": False,
            "draft_new_version": "",
            "draft_removable_storage_device": "",
            "draft_root_path": root_path,
            "draft_segment_extra_info": [],
            "draft_timeline_materials_size_": os.path.getsize(video_path.replace("/", "\\")) if os.path.exists(video_path.replace("/", "\\")) else 0,
            "draft_type": "",
            "draft_web_article_video_enter_from": "",
            "tm_draft_cloud_completed": "",
            "tm_draft_cloud_entry_id": -1,
            "tm_draft_cloud_modified": 0,
            "tm_draft_cloud_parent_entry_id": -1,
            "tm_draft_cloud_space_id": -1,
            "tm_draft_cloud_user_id": -1,
            "tm_draft_create": now_us,
            "tm_draft_modified": now_us,
            "tm_draft_removed": 0,
            "tm_duration": microseconds(video_info['duration'])
        }

    def _register_project(self, video_info, project_dir, folder_name, now_us):
        """
        Register the new project in CapCut's root_meta_info.json
        so it appears in the CapCut project list.
        """
        root_meta_path = os.path.join(self.output_dir, "root_meta_info.json")
        project_dir_capcut = project_dir.replace("\\", "/")
        root_path = self.output_dir.replace("\\", "/")

        # Load existing root_meta_info or create new
        if os.path.exists(root_meta_path):
            try:
                with open(root_meta_path, 'r', encoding='utf-8') as f:
                    root_meta = json.load(f)
            except (json.JSONDecodeError, Exception):
                root_meta = {
                    "all_draft_store": [],
                    "draft_ids": 0,
                    "root_path": root_path
                }
        else:
            root_meta = {
                "all_draft_store": [],
                "draft_ids": 0,
                "root_path": root_path
            }

        # Build the new project entry
        new_entry = {
            "cloud_draft_cover": False,
            "cloud_draft_sync": False,
            "draft_cloud_last_action_download": False,
            "draft_cloud_purchase_info": "",
            "draft_cloud_template_id": "",
            "draft_cloud_tutorial_info": "",
            "draft_cloud_videocut_purchase_info": "",
            "draft_cover": "",
            "draft_fold_path": project_dir_capcut,
            "draft_id": self.draft_id,
            "draft_is_ai_shorts": False,
            "draft_is_cloud_temp_draft": False,
            "draft_is_invisible": False,
            "draft_is_web_article_video": False,
            "draft_json_file": f"{project_dir_capcut}/draft_content.json",
            "draft_name": self.project_name,
            "draft_new_version": "",
            "draft_root_path": root_path,
            "draft_timeline_materials_size": 0,
            "draft_type": "",
            "draft_web_article_video_enter_from": "",
            "streaming_edit_draft_ready": True,
            "tm_draft_cloud_completed": "",
            "tm_draft_cloud_entry_id": -1,
            "tm_draft_cloud_modified": 0,
            "tm_draft_cloud_parent_entry_id": -1,
            "tm_draft_cloud_space_id": -1,
            "tm_draft_cloud_user_id": -1,
            "tm_draft_create": now_us,
            "tm_draft_modified": now_us,
            "tm_draft_removed": 0,
            "tm_duration": microseconds(video_info['duration'])
        }

        # Insert at beginning (newest first, like CapCut does)
        root_meta["all_draft_store"].insert(0, new_entry)
        root_meta["draft_ids"] = len(root_meta["all_draft_store"])

        # Write back (compact JSON, single line — matching CapCut format)
        with open(root_meta_path, 'w', encoding='utf-8') as f:
            json.dump(root_meta, f, ensure_ascii=False, separators=(',', ':'))


def create_capcut_project(video_path, speech_segments, project_name=None, output_dir=None, video_info=None):
    """
    Convenience function to create a CapCut project.
    
    Args:
        video_path: Path to the source video file
        speech_segments: List of (start_sec, end_sec) tuples
        project_name: Optional project name
        output_dir: Optional output directory
        video_info: Optional video metadata dict
        
    Returns:
        Path to the created project folder
    """
    if project_name is None:
        base_name = os.path.splitext(os.path.basename(video_path))[0]
        project_name = f"AutoCut - {base_name}"

    builder = CapCutProjectBuilder(project_name=project_name, output_dir=output_dir)
    return builder.build_project(video_path, speech_segments, video_info=video_info)
