import machine

timers = []

def start_tasks(tasks_config, action_callback):
    """Запускає задачі по режиму"""
    global timers
    stop_tasks()  # зупиняємо попередні
    timers = []

    for task in tasks_config:
        interval = task.get("interval", 60)
        action = task.get("action", "unknown")
        count = task.get("count", 0)  # скільки разів виконати (0 = безкінечно)

        executed = {"n": 0}  # локальний лічильник

        def handler(timer, a=action, c=count, state=executed, t=None):
            # Виконати дію
            action_callback(a)
            state["n"] += 1

            # Якщо count > 0 і вже виконали потрібну кількість — зупиняємо таймер
            if c > 0 and state["n"] >= c:
                try:
                    timer.deinit()
                    print(f" Task '{a}' finished after {state['n']} times")
                except:
                    pass

        t = machine.Timer(-1)
        t.init(
            period=interval * 1000,
            mode=machine.Timer.PERIODIC,
            callback=lambda x, h=handler: h(x, t=None)
        )
        timers.append(t)

    print(f" Started {len(timers)} tasks")


def stop_tasks():
    """Зупиняє всі задачі"""
    global timers
    for t in timers:
        try:
            t.deinit()
        except:
            pass
    timers = []
    print(" All tasks stopped")
