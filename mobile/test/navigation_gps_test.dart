import 'dart:async';

import 'package:disney_navigator/navigation_gps.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:geolocator/geolocator.dart';

void main() {
  final start = DateTime.utc(2026, 12, 15);
  Position fix({double accuracy = 10, DateTime? timestamp}) => Position(
    latitude: 28.417,
    longitude: -81.581,
    timestamp: timestamp ?? start,
    accuracy: accuracy,
    altitude: 0,
    altitudeAccuracy: 0,
    heading: 0,
    headingAccuracy: 0,
    speed: 0,
    speedAccuracy: 0,
  );

  test(
    'accepts precise position and rejects imprecise or stale fixes',
    () async {
      final good = fix();
      final result = await NavigationGps.precisePositions(
        Stream.fromIterable([
          fix(accuracy: 26),
          fix(timestamp: start.subtract(const Duration(seconds: 121))),
          good,
        ]),
        clock: () => start,
      ).toList();
      expect(result, [good]);
    },
  );

  test('disabled location services prevent GPS subscription', () async {
    await expectLater(
      NavigationGps.checkedPositions(
        isEnabled: () async => false,
        permission: () async => throw StateError('unexpected permission check'),
        source: () => throw StateError('unexpected GPS subscription'),
      ),
      emitsError(
        isA<NavigationGpsException>().having(
          (error) => error.message,
          'message',
          'Location services disabled',
        ),
      ),
    );
  });

  for (final access in [
    LocationPermission.denied,
    LocationPermission.deniedForever,
  ]) {
    test('permission $access prevents GPS subscription', () async {
      await expectLater(
        NavigationGps.checkedPositions(
          isEnabled: () async => true,
          permission: () async => access,
          source: () => throw StateError('unexpected GPS subscription'),
        ),
        emitsError(
          isA<NavigationGpsException>().having(
            (error) => error.message,
            'message',
            'Location permission required',
          ),
        ),
      );
    });
  }

  test('granted permission allows GPS subscription', () async {
    final position = fix(timestamp: DateTime.now());
    expect(
      await NavigationGps.checkedPositions(
        isEnabled: () async => true,
        permission: () async => LocationPermission.whileInUse,
        source: () => Stream.value(position),
      ).toList(),
      [position],
    );
  });

  test('emits at most once every five seconds', () async {
    var time = start;
    Stream<Position> source() async* {
      for (final seconds in [0, 2, 5, 9, 10]) {
        time = start.add(Duration(seconds: seconds));
        yield fix(timestamp: time);
      }
    }

    final result = await NavigationGps.precisePositions(
      source(),
      clock: () => time,
    ).toList();
    expect(result.map((p) => p.timestamp.difference(start).inSeconds), [
      0,
      5,
      10,
    ]);
  });

  test('propagates GPS source errors', () async {
    final error = StateError('GPS unavailable');
    await expectLater(
      NavigationGps.precisePositions(Stream<Position>.error(error)),
      emitsError(same(error)),
    );
  });

  test('cancellation releases upstream subscription', () async {
    final cancelled = Completer<void>();
    final source = StreamController<Position>(
      onCancel: () {
        cancelled.complete();
      },
    );
    final received = Completer<void>();
    final subscription =
        NavigationGps.precisePositions(
          source.stream,
          clock: () => start,
        ).listen((_) {
          received.complete();
        });
    source.add(fix());
    await received.future;
    await subscription.cancel();
    await cancelled.future;
    await source.close();
  });
}
