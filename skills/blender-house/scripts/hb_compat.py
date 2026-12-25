"""Blender 5.2 compatibility for Home Builder 5.1.

Blender 5.2 moved geometry-node modifier inputs from ID properties (mod["Input_2"]) to
mod.properties.inputs.Input_2.value. Home Builder 5.1.0 still uses the old form, so its
set_input / get_input / var_input / driver_input fail. This patches those four methods on
GeoNodeObject to use whichever API the running Blender supports.
"""

import importlib

HB_MOD = "bl_ext.blender_org.home_builder_5"


def _mod_and_ident(self, input_name):
    mod = self.obj.modifiers[self.obj.home_builder.mod_name]
    if input_name not in mod.node_group.interface.items_tree:
        raise ValueError(f"Input '{input_name}' not found in geometry node")
    return mod, mod.node_group.interface.items_tree[input_name].identifier


def _new_api(mod):
    return hasattr(mod, "properties") and hasattr(mod.properties, "inputs")


def _input_struct(mod, ident):
    return getattr(mod.properties.inputs, ident)


def set_input(self, input_name, value):
    mod, ident = _mod_and_ident(self, input_name)
    if _new_api(mod):
        _input_struct(mod, ident).value = value
    else:
        mod.node_group.interface_update(__import__("bpy").context)
        mod[ident] = value


def get_input(self, input_name):
    mod, ident = _mod_and_ident(self, input_name)
    return _input_struct(mod, ident).value if _new_api(mod) else mod[ident]


def _data_path(mod, ident):
    if _new_api(mod):
        return f'modifiers["{mod.name}"].properties.inputs.{ident}.value'
    return f'modifiers["{mod.name}"]["{ident}"]'


def var_input(self, input_name, name):
    hb_types = importlib.import_module(HB_MOD + ".hb_types")
    mod, ident = _mod_and_ident(self, input_name)
    return hb_types.Variable(self.obj.id_data, _data_path(mod, ident), name)


def driver_input(self, input_name, expression, variables=[]):
    hb_utils = importlib.import_module(HB_MOD + ".hb_utils")
    mod, ident = _mod_and_ident(self, input_name)
    driver = self.obj.driver_add(_data_path(mod, ident))
    hb_utils.add_driver_variables(driver, variables)
    driver.driver.expression = expression


def apply():
    hb_types = importlib.import_module(HB_MOD + ".hb_types")
    try:
        if hasattr(importlib.import_module(HB_MOD + ".hb_utils"), "GN_INPUTS_AS_RNA"):
            return "not needed: this Home Builder knows Blender 5.2"
    except ImportError:
        pass
    cls = hb_types.GeoNodeObject
    if getattr(cls, "_hb_compat_applied", False):
        return "already patched"
    cls.set_input, cls.get_input, cls.var_input, cls.driver_input = set_input, get_input, var_input, driver_input
    cls._hb_compat_applied = True
    return "patched GeoNodeObject for Blender 5.2 modifier inputs"
