"""Unit tests for the Mach-O dependency rules. Also run on non-Mac hosts."""
import unittest
from pathlib import Path

from deploy import Dependency, read_links, plugin_identity


class LinkTests(unittest.TestCase):
    def test_otool_preserves_spaces(self):
        output = ("Example App:\n"
                  "\t@rpath/QtCore.framework/Versions/5/QtCore "
                  "(compatibility version 5.15.0, current version 5.15.19)\n"
                  "\t/Build Dir/libx.dylib (compatibility version 1.0.0, "
                  "current version 1.0.0)\n")
        self.assertEqual(read_links(output), [
            "@rpath/QtCore.framework/Versions/5/QtCore",
            "/Build Dir/libx.dylib",
        ])

    def test_only_system_locations_are_exempt(self):
        for path in ["/usr/lib/libc++.1.dylib", "/System/Library/Frameworks/AppKit"]:
            self.assertTrue(Dependency(path).system)
        for path in ["/usr/local/lib/libjpeg.dylib", "/opt/homebrew/lib/libpng.dylib",
                     "@rpath/QtGui.framework/Versions/5/QtGui"]:
            self.assertFalse(Dependency(path).system)

    def test_versioned_framework(self):
        suffix = "QtCore.framework/Versions/5/QtCore"
        for prefix in ["@rpath/", "/opt/homebrew/opt/qt@5/lib/"]:
            dependency = Dependency(prefix + suffix)
            self.assertEqual(dependency.relative, Path(suffix))
            self.assertEqual(dependency.install_name,
                             "@executable_path/../Frameworks/" + suffix)

    def test_plugin_id_is_not_a_dependency(self):
        group = "platforms/libqcocoa.dylib"
        self.assertEqual(plugin_identity(group, ["/opt/qt/plugins/" + group]),
                         "@executable_path/../PlugIns/" + group)
        self.assertEqual(plugin_identity(group, ["/opt/qt/lib/QtCore"]), "")

    def test_plain_dylib(self):
        lib = Dependency("/opt/homebrew/opt/libpng/lib/libpng16.16.dylib")
        self.assertEqual(lib.relative, Path("libpng16.16.dylib"))

    def test_reject_escaping_name(self):
        with self.assertRaises(ValueError):
            Dependency("@rpath/Example.framework/../../escape").relative


if __name__ == "__main__":
    unittest.main()
