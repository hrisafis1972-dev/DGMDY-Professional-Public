# -*- coding: utf-8 -*-

def classFactory(iface):
    from .dgmdy_plugin import DGMDYPlugin
    return DGMDYPlugin(iface)
