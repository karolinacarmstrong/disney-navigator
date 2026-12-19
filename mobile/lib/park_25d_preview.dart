import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:maplibre_gl/maplibre_gl.dart' as ml;

/// Experimental local basemap. Not used for routing or access decisions.
class Park25dPreview extends StatefulWidget {
  const Park25dPreview({super.key});

  @override
  State<Park25dPreview> createState() => _Park25dPreviewState();
}

class _Park25dPreviewState extends State<Park25dPreview> {
  late final Future<String> _style = _loadStyle();

  Future<String> _loadStyle() async {
    final data = jsonDecode(
      await rootBundle.loadString('assets/maps/mk_preview.geojson'),
    );
    Map<String, dynamic> layer(
      String kind,
      String type,
      Map<String, dynamic> paint,
    ) => {
      'id': kind,
      'type': type,
      'source': 'park',
      'filter': [
        '==',
        ['get', 'kind'],
        kind,
      ],
      'paint': paint,
    };
    return jsonEncode({
      'version': 8,
      'glyphs': 'https://fonts.openmaptiles.org/{fontstack}/{range}.pbf',
      'sources': {
        'park': {
          'type': 'geojson',
          'data': data,
          'attribution': '© OpenStreetMap contributors',
        },
      },
      'layers': [
        {
          'id': 'background',
          'type': 'background',
          'paint': {'background-color': '#F1EBDD'},
        },
        layer('green', 'fill', {'fill-color': '#B1D29A'}),
        layer('water', 'fill', {'fill-color': '#76C7DF'}),
        layer('plaza', 'fill', {'fill-color': '#F4E5CC'}),
        {
          ...layer('path', 'line', {
            'line-color': '#B5A58A',
            'line-width': [
              'interpolate',
              ['linear'],
              ['zoom'],
              14,
              2,
              17,
              6,
              20,
              15,
            ],
          }),
          'id': 'path-outline',
        },
        layer('path', 'line', {
          'line-color': '#FFFAED',
          'line-width': [
            'interpolate',
            ['linear'],
            ['zoom'],
            14,
            1,
            17,
            4,
            20,
            12,
          ],
        }),
        layer('building', 'fill-extrusion', {
          'fill-extrusion-color': ['get', 'color'],
          'fill-extrusion-height': ['get', 'height'],
          'fill-extrusion-base': 0,
          'fill-extrusion-opacity': 1,
        }),
        layer('roof', 'fill-extrusion', {
          'fill-extrusion-color': ['get', 'color'],
          'fill-extrusion-height': ['get', 'height'],
          'fill-extrusion-base': ['get', 'base'],
        }),
        {
          ...layer('label', 'symbol', {
            'text-color': '#243D51',
            'text-halo-color': '#FFFFFF',
            'text-halo-width': 2,
          }),
          'minzoom': 16,
          'layout': {
            'text-field': ['get', 'name'],
            'text-font': ['Open Sans Regular'],
            'text-size': 13,
            'text-max-width': 10,
            'text-allow-overlap': false,
            'text-offset': [0, 1.2],
          },
        },
      ],
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Magic Kingdom — Park map')),
    body: Column(
      children: [
        Expanded(
          child: FutureBuilder<String>(
            future: _style,
            builder: (context, snapshot) {
              if (snapshot.hasError)
                return const Center(
                  child: Text(
                    'Preview could not load. Return to the standard map.',
                  ),
                );
              if (!snapshot.hasData)
                return const Center(child: CircularProgressIndicator());
              return ml.MapLibreMap(
                styleString: snapshot.data!,
                initialCameraPosition: const ml.CameraPosition(
                  target: ml.LatLng(28.4195, -81.581),
                  zoom: 17,
                  tilt: 45,
                  bearing: 0,
                ),
                minMaxZoomPreference: const ml.MinMaxZoomPreference(16, 20),
                cameraTargetBounds: ml.CameraTargetBounds(
                  ml.LatLngBounds(
                    southwest: const ml.LatLng(28.4160, -81.5870),
                    northeast: const ml.LatLng(28.4230, -81.5760),
                  ),
                ),
                tiltGesturesEnabled: true,
                rotateGesturesEnabled: true,
              );
            },
          ),
        ),
        const Padding(
          padding: EdgeInsets.all(4),
          child: Text(
            'Illustrative buildings • © OpenStreetMap contributors\nopenstreetmap.org/copyright',
            style: TextStyle(fontSize: 11),
            textAlign: TextAlign.center,
          ),
        ),
      ],
    ),
  );
}
