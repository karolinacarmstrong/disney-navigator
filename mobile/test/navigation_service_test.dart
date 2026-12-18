import 'dart:async';
import 'dart:convert';

import 'package:disney_navigator/navigation_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:latlong2/latlong.dart';

import 'navigation_route_test.dart' show fixture;

void main() {
  Future<dynamic> request(
    MockClient client, {
    Duration timeout = const Duration(seconds: 1),
  }) {
    addTearDown(client.close);
    return NavigationService(
      baseUrl: Uri.parse('http://localhost:8000'),
      client: client,
      timeout: timeout,
    ).route(
      park: 'AK',
      origin: const LatLng(28.35, -81.59),
      attraction: 'Example',
    );
  }

  test('Sends correct request and parses route', () async {
    final result = await request(
      MockClient((req) async {
        expect(req.method, 'POST');
        expect(req.url.toString(), 'http://localhost:8000/navigation/route');
        expect(req.headers['content-type'], contains('application/json'));
        expect(jsonDecode(req.body), {
          'park': 'AK',
          'latitude': 28.35,
          'longitude': -81.59,
          'attraction': 'Example',
        });
        return http.Response(jsonEncode(fixture()), 200);
      }),
    );
    expect(result.available, isTrue);
  });
  test('Preserves unavailable result', () async {
    final result = await request(
      MockClient(
        (_) async => http.Response(
          '{"status":"unavailable","reason":"entrance_unavailable"}',
          200,
        ),
      ),
    );
    expect(result.reason, 'entrance_unavailable');
  });
  test('Rejects HTTP errors', () async {
    for (final code in [422, 503]) {
      await expectLater(
        request(MockClient((_) async => http.Response('', code))),
        throwsA(
          isA<NavigationHttpException>().having(
            (e) => e.statusCode,
            'status',
            code,
          ),
        ),
      );
    }
  });
  test('Rejects malformed responses', () async {
    for (final body in ['not json', '[]', '{}']) {
      await expectLater(
        request(MockClient((_) async => http.Response(body, 200))),
        throwsFormatException,
      );
    }
  });
  test('Rejects mismatched route', () async {
    await expectLater(
      request(
        MockClient(
          (_) async => http.Response(
            jsonEncode(fixture()..['attraction'] = 'Other'),
            200,
          ),
        ),
      ),
      throwsFormatException,
    );
  });
  test('Times out', () async {
    await expectLater(
      request(
        MockClient((_) => Completer<http.Response>().future),
        timeout: Duration.zero,
      ),
      throwsA(isA<TimeoutException>()),
    );
  });
  test('Propagates connection errors', () async {
    await expectLater(
      request(MockClient((_) async => throw http.ClientException('offline'))),
      throwsA(isA<http.ClientException>()),
    );
  });
}
