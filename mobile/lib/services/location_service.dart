import 'package:geolocator/geolocator.dart';

class PunchLocation {
  final double latitude;
  final double longitude;
  final double? accuracyMeters;
  final bool mockSuspected;

  const PunchLocation({
    required this.latitude,
    required this.longitude,
    this.accuracyMeters,
    this.mockSuspected = false,
  });
}

class LocationException implements Exception {
  final String code;
  final String message;
  LocationException(this.code, this.message);
  @override
  String toString() => message;
}

class LocationService {
  Future<PunchLocation> currentForPunch() async {
    final serviceOn = await Geolocator.isLocationServiceEnabled();
    if (!serviceOn) {
      throw LocationException('GPS_OFF', 'Location services are disabled');
    }

    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }
    if (permission == LocationPermission.denied) {
      throw LocationException('GPS_DENIED', 'Location permission denied');
    }
    if (permission == LocationPermission.deniedForever) {
      throw LocationException('GPS_DENIED_FOREVER', 'Location permission permanently denied');
    }

    final pos = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        timeLimit: Duration(seconds: 20),
      ),
    );

    return PunchLocation(
      latitude: pos.latitude,
      longitude: pos.longitude,
      accuracyMeters: pos.accuracy,
      mockSuspected: pos.isMocked,
    );
  }
}
