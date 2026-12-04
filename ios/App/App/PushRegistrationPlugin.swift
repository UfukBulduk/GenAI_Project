import Foundation
import Capacitor
import UserNotifications

@objc(PushRegistrationPlugin)
public class PushRegistrationPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "PushRegistrationPlugin"
    public let jsName = "PushRegistration"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "requestPermission", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "getToken", returnType: CAPPluginReturnPromise)
    ]

    @objc public func requestPermission(_ call: CAPPluginCall) {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .badge, .sound]) { granted, error in
            guard granted, error == nil else {
                call.resolve(["granted": false])
                return
            }
            DispatchQueue.main.async {
                UIApplication.shared.registerForRemoteNotifications()
                call.resolve(["granted": true])
            }
        }
    }

    @objc public func getToken(_ call: CAPPluginCall) {
        let token = UserDefaults.standard.string(forKey: "apnsDeviceToken")
        call.resolve(["token": token])
    }
}
