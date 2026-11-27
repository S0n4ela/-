from container import Container
from services import Logger, DB, UserService, OrderService

container = Container()
container.register('logger',        lambda c: Logger(),        'singleton')
container.register('db',            lambda c: DB(),            'scoped')
container.register('user_service',  lambda c: UserService(c, None), 'transient')
container.register('order_service', lambda c: OrderService(c, None), 'transient')


print('DI Container запущен!')
print(f'Зарегистрировано: {len(container._reg)} зависимостей')
for name, (_, mode) in container._reg.items():
    print(f'  - {name} ({mode})')
print()

print(' Тест 1: Получение юзера ')
scope1 = container.create_scope()
user_service = UserService(container, scope1)
user_service.get_user(42)

print()
print(' Тест 2: Получение заказа ')
scope2 = container.create_scope()
order_service = OrderService(container, scope2)
order_service.get_order(7)

print()
print(' Тест 3: Singleton (logger один и тот же) ')
logger1 = container.resolve('logger')
logger2 = container.resolve('logger')
print(f'logger1 is logger2: {logger1 is logger2}')

print()
print(' Тест 4: Scoped (db один в рамках scope) ')
scope3 = container.create_scope()
db1 = container.resolve('db', scope3)
db2 = container.resolve('db', scope3)
print(f'db1 is db2 (в одном scope): {db1 is db2}')

scope4 = container.create_scope()
db3 = container.resolve('db', scope4)
print(f'db1 is db3 (в разных scope): {db1 is db3}')

print()
print(' Тест 5: Transient (сервисы разные) ')
us1 = UserService(container, None)
us2 = UserService(container, None)
print(f'us1 is us2: {us1 is us2}')

print()
print('Готово!')