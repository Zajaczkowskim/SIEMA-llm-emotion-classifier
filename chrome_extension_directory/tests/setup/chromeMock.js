// Mock Chrome API for testing
const chromeMock = {
  storage: {
    sync: {
      get: jest.fn((keys, callback) => {
        const mockData = {
          theme: 'dark',
          apiProvider: 'local',
          openaiApiKey: '',
          openaiModel: 'gpt-4o',
        };
        
        if (callback) {
          callback(mockData);
        }
        return Promise.resolve(mockData);
      }),
      set: jest.fn((data, callback) => {
        if (callback) {
          callback();
        }
        return Promise.resolve();
      }),
    },
    local: {
      get: jest.fn((keys, callback) => {
        if (callback) {
          callback({});
        }
        return Promise.resolve({});
      }),
      set: jest.fn((data, callback) => {
        if (callback) {
          callback();
        }
        return Promise.resolve();
      }),
    },
  },
  runtime: {
    onMessage: {
      addListener: jest.fn(),
      removeListener: jest.fn(),
    },
    sendMessage: jest.fn((message, callback) => {
      if (callback) {
        callback({});
      }
      return Promise.resolve({});
    }),
  },
  tabs: {
    query: jest.fn((query, callback) => {
      const tabs = [{ id: 1 }];
      if (callback) {
        callback(tabs);
      }
      return Promise.resolve(tabs);
    }),
    sendMessage: jest.fn((tabId, message, callback) => {
      if (callback) {
        callback({});
      }
      return Promise.resolve({});
    }),
  },
};

global.chrome = chromeMock;

module.exports = chromeMock;
