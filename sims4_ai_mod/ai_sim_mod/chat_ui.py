"""
chat_ui.py — Display AI responses as in-game notifications.

Uses The Sims 4's built-in notification dialog system to show
the Sim's AI-generated messages as popup notifications.
"""

import services
import sims4.localization
from ui.ui_dialog_notification import UiDialogNotification
from sims4.localization import LocalizationHelperTuning


def _create_localized_string(text):
    """Create a localized string token from raw text for the notification."""
    return lambda *_, **__: LocalizationHelperTuning.get_raw_text(text)


def show_sim_message(sim_info, message_text):
    """
    Show a notification popup in-game with the Sim's AI response.

    Args:
        sim_info: The SimInfo of the talking Sim
        message_text: The AI-generated response text
    """
    try:
        sim_name = f"{sim_info.first_name} {sim_info.last_name}"
        title_text = f"💬 {sim_name} says:"

        # Create the notification dialog
        notification = UiDialogNotification.TunableFactory().default(
            sim_info,
            text=_create_localized_string(message_text),
            title=_create_localized_string(title_text),
            urgency=UiDialogNotification.UiDialogNotificationUrgency.DEFAULT,
            information_level=UiDialogNotification.UiDialogNotificationLevel.SIM,
            expand_behavior=UiDialogNotification.UiDialogNotificationExpandBehavior.FORCE_EXPAND,
        )
        notification.show_dialog()
    except Exception as e:
        # Fallback: try a simpler notification approach
        _show_fallback_notification(sim_info, message_text, e)


def _show_fallback_notification(sim_info, message_text, original_error):
    """Fallback notification method if the primary one fails."""
    try:
        from ui.ui_dialog import UiDialogOkCancel
        sim_name = f"{sim_info.first_name} {sim_info.last_name}"

        dialog = UiDialogOkCancel.TunableFactory().default(
            sim_info,
            text=_create_localized_string(f"{sim_name}: {message_text}"),
            title=_create_localized_string("SimAI Chat"),
        )
        dialog.show_dialog()
    except Exception:
        # Last resort: print to cheat console
        import sims4.commands
        sims4.commands.output(
            f"[SimAI] {sim_info.first_name}: {message_text}",
            None
        )


def show_system_message(text):
    """Show a system/error message notification."""
    try:
        client = services.client_manager().get_first_client()
        sim_info = client.active_sim.sim_info if client else None
        if sim_info:
            notification = UiDialogNotification.TunableFactory().default(
                sim_info,
                text=_create_localized_string(text),
                title=_create_localized_string("🤖 SimAI"),
                urgency=UiDialogNotification.UiDialogNotificationUrgency.DEFAULT,
            )
            notification.show_dialog()
    except Exception:
        import sims4.commands
        sims4.commands.output(f"[SimAI] {text}", None)


def show_cheat_output(text, connection):
    """Print a message to the cheat console."""
    try:
        import sims4.commands
        sims4.commands.output(text, connection)
    except Exception:
        pass
