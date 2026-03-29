#!/usr/bin/env python3
"""Extensible plugin system: discovery, lifecycle, hooks, dependencies."""
import sys
from collections import defaultdict

class Plugin:
    def __init__(self, name, version="1.0", deps=None):
        self.name,self.version = name,version
        self.deps = deps or []; self.enabled = False; self.hooks = {}
    def on_activate(self): pass
    def on_deactivate(self): pass

class PluginManager:
    def __init__(self):
        self.plugins = {}; self.hooks = defaultdict(list)
        self.load_order = []; self.log = []
    def register(self, plugin):
        self.plugins[plugin.name] = plugin
        self.log.append(f"Registered: {plugin.name} v{plugin.version}")
    def activate(self, name):
        plugin = self.plugins.get(name)
        if not plugin: return False
        for dep in plugin.deps:
            if dep not in self.plugins or not self.plugins[dep].enabled:
                self.activate(dep)
        plugin.enabled = True; plugin.on_activate()
        self.load_order.append(name)
        for hook_name, fn in plugin.hooks.items(): self.hooks[hook_name].append((name, fn))
        self.log.append(f"Activated: {name}")
        return True
    def deactivate(self, name):
        plugin = self.plugins.get(name)
        if not plugin: return
        dependents = [p.name for p in self.plugins.values() if name in p.deps and p.enabled]
        for d in dependents: self.deactivate(d)
        plugin.enabled = False; plugin.on_deactivate()
        self.hooks = defaultdict(list, {k:[(n,f) for n,f in v if n!=name] for k,v in self.hooks.items()})
        self.log.append(f"Deactivated: {name}")
    def trigger(self, hook_name, *args, **kwargs):
        results = []
        for name, fn in self.hooks.get(hook_name, []):
            results.append((name, fn(*args, **kwargs)))
        return results

class LoggerPlugin(Plugin):
    def __init__(self):
        super().__init__("logger", "1.0")
        self.hooks = {"on_request": lambda req: f"[LOG] {req}", "on_response": lambda resp: f"[LOG] -> {resp}"}

class AuthPlugin(Plugin):
    def __init__(self):
        super().__init__("auth", "1.0", deps=["logger"])
        self.hooks = {"on_request": lambda req: f"[AUTH] verified {req}"}

class CachePlugin(Plugin):
    def __init__(self):
        super().__init__("cache", "1.0")
        self.hooks = {"on_request": lambda req: f"[CACHE] check {req}"}

def main():
    pm = PluginManager()
    pm.register(LoggerPlugin()); pm.register(AuthPlugin()); pm.register(CachePlugin())
    pm.activate("auth"); pm.activate("cache")
    print("Plugins:", [(p.name, p.enabled) for p in pm.plugins.values()])
    print("Load order:", pm.load_order)
    results = pm.trigger("on_request", "GET /api/users")
    for name, result in results: print(f"  {result}")
    pm.deactivate("logger")
    print("After deactivating logger:", [(p.name, p.enabled) for p in pm.plugins.values()])

if __name__ == "__main__": main()
