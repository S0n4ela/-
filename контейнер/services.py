class Logger:
    def log(self, msg):
        print(f'[LOG]: {msg}')


class DB:
    def __init__(self):
        self.id = 1

    def query(self, sql):
        result = f'Result from DB#{self.id}: {sql}'
        print(f'[DB]: {result}')
        return result


class UserService:
    def __init__(self, container, scope):
        self.logger = container.resolve('logger')
        self.db = container.resolve('db', scope)

    def get_user(self, user_id):
        self.logger.log(f'Getting user {user_id}')
        result = self.db.query(f'SELECT * FROM users WHERE id={user_id}')
        print(f'[UserService]: вернул -> {result}')
        return result


class OrderService:
    def __init__(self, container, scope):
        self.logger = container.resolve('logger')
        self.db = container.resolve('db', scope)

    def get_order(self, order_id):
        self.logger.log(f'Getting order {order_id}')
        result = self.db.query(f'SELECT * FROM orders WHERE id={order_id}')
        print(f'[OrderService]: вернул -> {result}')
        return result