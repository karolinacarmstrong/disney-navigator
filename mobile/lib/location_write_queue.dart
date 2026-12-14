class LocationWriteQueue {
  Future<void> _tail = Future<void>.value();

  Future<T?> enqueue<T>({
    required bool Function() isCurrent,
    required Future<T> Function() operation,
  }) {
    final result = _tail.then<T?>((_) async {
      if (!isCurrent()) return null;
      return await operation();
    });

    _tail = result.then<void>(
      (_) {},
      onError: (Object error, StackTrace stackTrace) {},
    );

    return result;
  }
}
