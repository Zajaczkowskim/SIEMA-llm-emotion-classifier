require('@testing-library/jest-dom');
require('./chromeMock');

// Load config globally so modules/api.js can use it
const configModule = require('../../chrome-extension/modules/config.js');
Object.assign(global, configModule);

global.console = {
  ...console,
  log: jest.fn(),
  debug: jest.fn(),
  info: jest.fn(),
  warn: jest.fn(),
  error: jest.fn(),
};

global.fetch = jest.fn();

beforeEach(() => {
  jest.clearAllMocks();
  fetch.mockClear();
});
