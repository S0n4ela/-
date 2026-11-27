class Container:
    def __init__(self):
        self._reg = {}
        self._singletons = {}

    def register(self, name, factory, mode='singleton'):
        self._reg[name] = (factory, mode)
        return self

    def resolve(self, name, scope=None):
        factory, mode = self._reg[name]
        if mode == 'singleton':
            if name not in self._singletons:
                self._singletons[name] = factory(self)
            return self._singletons[name]
        if mode == 'scoped':
            cache = scope.setdefault('cache', {})
            if name not in cache:
                cache[name] = factory(self)
            return cache[name]
        return factory(self)

    def create_scope(self):
        return {'cache': {}}