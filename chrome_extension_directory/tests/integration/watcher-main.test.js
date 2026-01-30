/**
 * Integration Tests for startBubbleWatcher and main
 * Testing MutationObserver and initialization
 */

// Mock Chrome API before importing
global.chrome = {
  storage: {
    sync: {
      get: jest.fn((keys, callback) => {
        callback({ theme: 'dark', apiProvider: 'local', openaiApiKey: 'sk-test', openaiModel: 'gpt-4o' });
      })
    }
  },
  runtime: {
    onMessage: {
      addListener: jest.fn()
    }
  }
};

global.fetch = jest.fn();
global.alert = jest.fn();

const { startBubbleWatcher, main, detectPlatform } = require('../../chrome-extension/content.js');

describe('startBubbleWatcher Tests', () => {
  let mockObserver;
  let observerCallback;
  let mockStyleizeCallback;

  beforeEach(() => {
    document.body.innerHTML = '';
    jest.clearAllMocks();
    
    // Mock stylize callback
    mockStyleizeCallback = jest.fn();
    
    // Mock MutationObserver
    mockObserver = {
      observe: jest.fn(),
      disconnect: jest.fn()
    };
    
    global.MutationObserver = jest.fn((callback) => {
      observerCallback = callback;
      return mockObserver;
    });
  });

  test('should create MutationObserver', () => {
    startBubbleWatcher(mockStyleizeCallback);
    
    expect(global.MutationObserver).toHaveBeenCalled();
    expect(mockObserver.observe).toHaveBeenCalledWith(
      document.body,
      {
        childList: true,
        subtree: true
      }
    );
  });

  test('should return observer instance', () => {
    const observer = startBubbleWatcher(mockStyleizeCallback);
    
    expect(observer).toBe(mockObserver);
  });

  test('should trigger stylization when new message row added', () => {
    jest.useFakeTimers();
    const setTimeoutSpy = jest.spyOn(global, 'setTimeout');
    startBubbleWatcher(mockStyleizeCallback);
    
    const newRow = document.createElement('div');
    newRow.setAttribute('role', 'row');
    
    const mutations = [{
      type: 'childList',
      addedNodes: [newRow]
    }];
    
    observerCallback(mutations);
    
    expect(setTimeoutSpy).toHaveBeenCalledWith(expect.any(Function), 300);
    
    setTimeoutSpy.mockRestore();
    jest.useRealTimers();
  });

  test('should trigger stylization when message with testid added', () => {
    jest.useFakeTimers();
    const setTimeoutSpy = jest.spyOn(global, 'setTimeout');
    startBubbleWatcher(mockStyleizeCallback);
    
    const newMessage = document.createElement('div');
    newMessage.setAttribute('data-testid', 'message-content');
    
    const mutations = [{
      type: 'childList',
      addedNodes: [newMessage]
    }];
    
    observerCallback(mutations);
    
    expect(setTimeout).toHaveBeenCalled();
    
    jest.useRealTimers();
  });

  test('should trigger stylization when container with messages added', () => {
    jest.useFakeTimers();
    const setTimeoutSpy = jest.spyOn(global, 'setTimeout');
    startBubbleWatcher(mockStyleizeCallback);
    
    const container = document.createElement('div');
    const row = document.createElement('div');
    row.setAttribute('role', 'row');
    container.appendChild(row);
    
    const mutations = [{
      type: 'childList',
      addedNodes: [container]
    }];
    
    observerCallback(mutations);
    
    expect(setTimeout).toHaveBeenCalled();
    
    jest.useRealTimers();
  });

  test('should not trigger stylization for non-message nodes', () => {
    jest.useFakeTimers();
    const setTimeoutSpy = jest.spyOn(global, 'setTimeout');
    startBubbleWatcher();
    
    const regularDiv = document.createElement('div');
    
    const mutations = [{
      type: 'childList',
      addedNodes: [regularDiv]
    }];
    
    observerCallback(mutations);
    
    // Should not schedule stylization
    expect(setTimeoutSpy).not.toHaveBeenCalled();
    
    setTimeoutSpy.mockRestore();
    jest.useRealTimers();
  });

  test('should handle text node additions gracefully', () => {
    startBubbleWatcher();
    
    const textNode = document.createTextNode('Hello');
    
    const mutations = [{
      type: 'childList',
      addedNodes: [textNode]
    }];
    
    expect(() => {
      observerCallback(mutations);
    }).not.toThrow();
  });

  test('should handle multiple mutations', () => {
    jest.useFakeTimers();
    const setTimeoutSpy = jest.spyOn(global, 'setTimeout');
    startBubbleWatcher(mockStyleizeCallback);
    
    const row1 = document.createElement('div');
    row1.setAttribute('role', 'row');
    
    const row2 = document.createElement('div');
    row2.setAttribute('role', 'row');
    
    const mutations = [
      { type: 'childList', addedNodes: [row1] },
      { type: 'childList', addedNodes: [row2] }
    ];
    
    observerCallback(mutations);
    
    expect(setTimeoutSpy).toHaveBeenCalledTimes(1);
    
    setTimeoutSpy.mockRestore();
    jest.useRealTimers();
  });
});

describe('main Function Tests', () => {
  beforeEach(() => {
    document.body.innerHTML = '';
    jest.clearAllMocks();
    jest.useFakeTimers();
    global.alert = jest.fn();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  test('should detect messenger platform', async () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: 'www.messenger.com',
        pathname: '/t/12345',
        href: 'https://www.messenger.com/t/12345'
      },
      writable: true
    });

    await main();

    expect(global.alert).not.toHaveBeenCalled();
  });

  test('should show alert for unsupported platform', async () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: 'www.twitter.com',
        pathname: '/messages',
        href: 'https://www.twitter.com/messages'
      },
      writable: true
    });

    await main();

    expect(global.alert).toHaveBeenCalledWith(
      expect.stringContaining('Unsupported platform')
    );
  });

  test('should start bubble watcher on supported platform', async () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: 'messenger.com',
        pathname: '/t/123'
      },
      writable: true
    });

    const mockObserver = {
      observe: jest.fn(),
      disconnect: jest.fn()
    };
    
    global.MutationObserver = jest.fn(() => mockObserver);

    await main();

    jest.advanceTimersByTime(1000);

    expect(global.MutationObserver).toHaveBeenCalled();
  });

  test('should handle errors in main gracefully', async () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: 'messenger.com',
        pathname: '/t/123'
      },
      writable: true
    });

    // Force an error by making querySelector throw
    const originalQuerySelector = document.querySelectorAll;
    document.querySelectorAll = jest.fn(() => {
      throw new Error('DOM error');
    });

    await expect(main()).resolves.not.toThrow();

    document.querySelectorAll = originalQuerySelector;
  });
});

describe('Platform Detection Edge Cases', () => {
  test('should detect messenger without www', () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: 'messenger.com',
        pathname: '/t/123'
      },
      writable: true
    });

    const platform = detectPlatform();
    expect(platform).toBe('messenger');
  });

  test('should be case insensitive', () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: 'MESSENGER.COM',
        pathname: '/T/123'
      },
      writable: true
    });

    const platform = detectPlatform();
    expect(platform).toBe('messenger');
  });

  test('should return null for empty hostname', () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: '',
        pathname: '/'
      },
      writable: true
    });

    const platform = detectPlatform();
    expect(platform).toBeNull();
  });

  test('should return null for localhost', () => {
    Object.defineProperty(window, 'location', {
      value: { 
        hostname: 'localhost',
        pathname: '/test'
      },
      writable: true
    });

    const platform = detectPlatform();
    expect(platform).toBeNull();
  });
});
