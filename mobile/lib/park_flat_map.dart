import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

LatLng parkCenter(String park) => switch (park) {
  'AK' => const LatLng(28.358, -81.590),
  'EPCOT' => const LatLng(28.374, -81.549),
  'HS' => const LatLng(28.357, -81.560),
  _ => const LatLng(28.4195, -81.581),
};

class ParkFlatMap extends StatefulWidget {
  const ParkFlatMap({
    super.key,
    required this.park,
    required this.center,
    required this.markers,
    this.gps,
  });
  final String park;
  final LatLng center;
  final LatLng? gps;
  final List<Marker> markers;
  @override
  State<ParkFlatMap> createState() => _ParkFlatMapState();
}

class _ParkFlatMapState extends State<ParkFlatMap> {
  final controller = MapController();
  late Future<Map<String, dynamic>> data;
  bool ready = false;
  static final cache = <String, Future<Map<String, dynamic>>>{};
  void load() {
    ready = false;
    data = cache.putIfAbsent(
      widget.park,
      () async => jsonDecode(
        await rootBundle.loadString('assets/maps/${widget.park}_flat.geojson'),
      ) as Map<String, dynamic>,
    );
  }

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void didUpdateWidget(covariant ParkFlatMap oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.park != widget.park) {
      load();
    } else if (ready && oldWidget.gps == null && widget.gps != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted && ready) controller.move(widget.gps!, 17);
      });
    }
  }

  List<LatLng> points(dynamic raw) => (raw as List)
      .map((p) => LatLng((p[1] as num).toDouble(), (p[0] as num).toDouble()))
      .toList();
  @override
  Widget build(BuildContext context) => FutureBuilder<Map<String, dynamic>>(
    future: data,
    builder: (context, snapshot) {
      if (snapshot.hasError)
        return const Center(child: Text('Map unavailable'));
      if (!snapshot.hasData)
        return const Center(child: CircularProgressIndicator());
      final polygons = <Polygon>[];
      final paths = <Polyline>[];
      final labels = <Marker>[];
      for (final f in snapshot.data!['features']) {
        final kind = f['properties']['kind'];
        final g = f['geometry'];
        final c = g['coordinates'];
        final color = switch (kind) {
          'green' => const Color(0xffb9d6a1),
          'water' => const Color(0xff91cfe1),
          'plaza' => const Color(0xfffff1d7),
          _ => const Color(0xffcbb5a5),
        };
        if (g['type'] == 'Polygon' || g['type'] == 'MultiPolygon') {
          for (final rings in (g['type'] == 'Polygon' ? [c] : c)) {
            polygons.add(
              Polygon(
                points: points(rings[0]),
                holePointsList: [
                  for (final ring in (rings as List).skip(1)) points(ring),
                ],
                color: color,
                borderColor: kind == 'building'
                    ? const Color(0xffa69585)
                    : color,
                borderStrokeWidth: kind == 'building' ? 0.7 : 0,
              ),
            );
          }
        } else if (g['type'] == 'LineString' ||
            g['type'] == 'MultiLineString') {
          for (final line in (g['type'] == 'LineString' ? [c] : c)) {
            paths.add(
              Polyline(
                points: points(line),
                strokeWidth: 3,
                color: const Color(0xfffff8e8),
                borderStrokeWidth: 1,
                borderColor: const Color(0xffc5b59a),
              ),
            );
          }
        } else if (kind == 'label' && g['type'] == 'Point') {
          labels.add(
            Marker(
              point: LatLng((c[1] as num).toDouble(), (c[0] as num).toDouble()),
              width: 100,
              height: 30,
              child: Text(
                '${f['properties']['name']}',
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 9, color: Color(0xff334155)),
              ),
            ),
          );
        }
      }
      return Stack(
        children: [
          FlutterMap(
            key: ValueKey(widget.park),
            mapController: controller,
            options: MapOptions(
              initialCenter: widget.center,
              initialZoom: 17,
              minZoom: 15,
              maxZoom: 19,
              backgroundColor: const Color(0xffe8e6d5),
              onMapReady: () {
                ready = true;
              },
            ),
            children: [
              PolygonLayer(polygons: polygons),
              PolylineLayer(polylines: paths),
              MarkerLayer(markers: [...labels, ...widget.markers]),
            ],
          ),
          Positioned(
            right: 8,
            bottom: 8,
            child: FloatingActionButton.small(
              heroTag: null,
              onPressed: () {
                if (ready)
                  controller.move(widget.gps ?? parkCenter(widget.park), 17);
              },
              child: const Icon(Icons.my_location),
            ),
          ),
        ],
      );
    },
  );
  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }
}
