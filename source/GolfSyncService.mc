import Toybox.Application.Storage;
import Toybox.Background;
import Toybox.Communications;
import Toybox.Lang;
import Toybox.System;

(:background)
class GolfSyncService extends System.ServiceDelegate {
    function initialize() {
        ServiceDelegate.initialize();
    }

    function onPhoneAppMessage(msg as Communications.PhoneAppMessage) as Void {
        var data = msg.data;
        if (data instanceof Dictionary && data["version"] == 1) {
            var score = data["lastRound.score"];
            var relation = data["lastRound.scoreRelation"];
            if (score instanceof String && relation instanceof String &&
                score.length() > 0 && score.length() <= 4 && relation.length() > 0 && relation.length() <= 5) {
                var stored = { "lastRound.score" => score, "lastRound.scoreRelation" => relation };
                var keys = ["lastRound.hcp", "lastRound.fairways", "lastRound.gir", "lastRound.putts", "lastRound.netScore"];
                for (var i = 0; i < keys.size(); i++) {
                    var key = keys[i];
                    var value = data[key];
                    if (value instanceof String && value.length() <= 32) {
                        stored[key] = value;
                    }
                }
                var avg = data["lastRound.puttsAvg"];
                if ((avg instanceof Float || avg instanceof Number) && avg >= 0 && avg < 99) {
                    stored["lastRound.puttsAvg"] = avg;
                }
                Storage.setValue("lastRound.snapshot", stored);
                Background.exit(true);
                return;
            }
        }
        Background.exit(null);
    }
}
