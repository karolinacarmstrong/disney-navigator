import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:disney_navigator/location_write_queue.dart';

void main() {
  test('writes execute in submission order', () async {
    final queue = LocationWriteQueue();
    final gate = Completer<void>();
    final events = <String>[];

    final first = queue.enqueue<int>(
      isCurrent: () => true,
      operation: () async {
        events.add('GPS started');
        await gate.future;
        events.add('GPS saved');
        return 1;
      },
    );

    final second = queue.enqueue<int>(
      isCurrent: () => true,
      operation: () async {
        events.add('Manual saved');
        return 2;
      },
    );

    await Future<void>.delayed(Duration.zero);

    expect(events, ['GPS started']);

    gate.complete();

    expect(await first, 1);
    expect(await second, 2);

    expect(events, ['GPS started', 'GPS saved', 'Manual saved']);
  });

  test('obsolete pending writes are skipped', () async {
    final queue = LocationWriteQueue();
    final gate = Completer<void>();
    var version = 1;
    var obsoleteExecuted = false;

    final first = queue.enqueue<int>(
      isCurrent: () => true,
      operation: () async {
        await gate.future;
        return 1;
      },
    );

    final obsolete = queue.enqueue<int>(
      isCurrent: () => version == 1,
      operation: () async {
        obsoleteExecuted = true;
        return 2;
      },
    );

    version = 2;

    final latest = queue.enqueue<int>(
      isCurrent: () => version == 2,
      operation: () async => 3,
    );

    gate.complete();

    expect(await first, 1);
    expect(await obsolete, isNull);
    expect(await latest, 3);
    expect(obsoleteExecuted, isFalse);
  });

  test('failed writes do not block the queue', () async {
    final queue = LocationWriteQueue();

    final failed = queue.enqueue<int>(
      isCurrent: () => true,
      operation: () async {
        throw StateError('Network failure');
      },
    );

    final recovered = queue.enqueue<int>(
      isCurrent: () => true,
      operation: () async => 10,
    );

    await expectLater(failed, throwsStateError);
    expect(await recovered, 10);
  });

  test('invalidated requests never start', () async {
    final queue = LocationWriteQueue();
    var executed = false;

    final result = await queue.enqueue<int>(
      isCurrent: () => false,
      operation: () async {
        executed = true;
        return 1;
      },
    );

    expect(result, isNull);
    expect(executed, isFalse);
  });

  test('only one write runs at a time', () async {
    final queue = LocationWriteQueue();
    var active = 0;
    var maximum = 0;

    final operations = List.generate(
      20,
      (index) => queue.enqueue<int>(
        isCurrent: () => true,
        operation: () async {
          active++;
          if (active > maximum) maximum = active;

          await Future<void>.delayed(const Duration(milliseconds: 1));

          active--;
          return index;
        },
      ),
    );

    final results = await Future.wait(operations);

    expect(maximum, 1);
    expect(results, List.generate(20, (i) => i));
  });
}
