from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

import yaml

from openmaptiles.imposm import create_imposm3_mapping


class ImposmTagsTestCase(TestCase):

    @staticmethod
    def _write_yaml(path: Path, data):
        path.write_text(yaml.safe_dump(data, sort_keys=False), encoding='utf-8')

    def _make_tileset(self, mapping_tags):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            layer_dir = base / 'layer1'
            layer_dir.mkdir(parents=True, exist_ok=True)

            mapping = {
                'tags': mapping_tags,
                'tables': {
                    'test_point': {
                        'type': 'point',
                        'columns': [
                            {'name': 'osm_id', 'type': 'id'},
                            {'name': 'geometry', 'type': 'geometry'},
                            {'name': 'tags', 'type': 'hstore_tags'},
                        ],
                        'mapping': {'natural': ['peak']},
                    }
                }
            }
            self._write_yaml(layer_dir / 'mapping.yaml', mapping)

            layer = {
                'layer': {
                    'id': 'layer1',
                    'buffer_size': 4,
                    'datasource': {
                        'geometry_field': 'geometry',
                        'srid': 900913,
                        'query': '(SELECT !bbox! as geometry) AS t',
                    },
                },
                'datasources': [
                    {'type': 'imposm3', 'mapping_file': './mapping.yaml'}
                ]
            }
            self._write_yaml(layer_dir / 'layer1.yaml', layer)

            tileset = {
                'tileset': {
                    'layers': ['layer1/layer1.yaml'],
                    'name': 'test_tileset',
                    'version': '1.0.0',
                    'id': 'test_tileset',
                    'description': 'desc',
                    'attribution': 'attr',
                    'center': [0, 0, 0],
                    'bounds': [-180, -85, 180, 85],
                    'maxzoom': 14,
                    'minzoom': 0,
                    'pixel_scale': 256,
                    'languages': ['en', 'de'],
                    'defaults': {
                        'srs': 'epsg:3857',
                        'datasource': {'srid': 900913},
                    },
                }
            }
            self._write_yaml(base / 'tileset.yaml', tileset)

            result = create_imposm3_mapping(str(base / 'tileset.yaml'))

        return result

    def test_legacy_include_mode(self):
        result = self._make_tileset({'include': ['access', 'name:en']})

        self.assertIn('include', result['tags'])
        self.assertNotIn('load_all', result['tags'])
        self.assertNotIn('exclude', result['tags'])
        self.assertIn('access', result['tags']['include'])

    def test_load_all_mode_wins_over_include(self):
        result = self._make_tileset({
            'include': ['access'],
            'load_all': True,
            'exclude': ['source'],
        })

        self.assertEqual(result['tags'], {
            'load_all': True,
            'exclude': ['source'],
        })

    def test_reject_invalid_load_all_type(self):
        self.assertRaisesRegex(
            ValueError,
            'tags/load_all must be a boolean',
            self._make_tileset,
            {'load_all': 'true'},
        )


if __name__ == '__main__':
    main()
