import Toybox.Application;
import Toybox.Background;
import Toybox.System;
import Toybox.Lang;
import Toybox.WatchUi;

(:background)
class GolfStyleApp extends Application.AppBase {
    private var _editMode as Boolean = false;

    function initialize() {
        AppBase.initialize();
    }

    function onStart(state as Dictionary?) as Void {
        Background.registerForPhoneAppMessageEvent();
        if (state != null) {
            var editorActive = state[:launchedFromWatchFaceSettingsEditor] as Boolean?;
            if (editorActive) {
                _editMode = true;
            }
        }
    }

    function getServiceDelegate() as [System.ServiceDelegate] {
        return [new GolfSyncService()];
    }

    function onBackgroundData(data as Application.PersistableType) as Void {
        WatchUi.requestUpdate();
    }

    function getInitialView() {
        var view = new GolfStyleView(_editMode);
        if (_editMode) {
            return [ view, new GolfStyleDelegate(view) ];
        }
        return [ view ];
    }
}
