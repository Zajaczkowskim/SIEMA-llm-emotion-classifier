/**
 * Unit Tests for UI Component Creation
 * Testing functions that create DOM elements
 */

const {
  createButton,
  createExplanationBox
} = require('../../chrome-extension/content.js');

describe('UI Components', () => {
  describe('createButton', () => {
    test('should create default button', () => {
      // Act
      const btn = createButton('default');
      
      // Assert
      expect(btn.tagName).toBe('BUTTON');
      expect(btn.className).toBe('explain-btn');
      expect(btn.innerHTML).toBe('Explain with AI');
      expect(btn.disabled).toBe(false);
    });

    test('should create analyzing button', () => {
      const btn = createButton('analyzing');
      
      expect(btn.disabled).toBe(true);
      expect(btn.classList.contains('loading')).toBe(true);
      expect(btn.innerHTML).toContain('Analyzing...');
      expect(btn.innerHTML).toContain('spinner');
    });

    test('should create success button', () => {
      const btn = createButton('success');
      
      expect(btn.classList.contains('success')).toBe(true);
      expect(btn.innerHTML).toBe('✓ Explained');
      expect(btn.disabled).toBe(false);
    });

    test('should always have explain-btn class', () => {
      const states = ['default', 'analyzing', 'success'];
      
      states.forEach(state => {
        const btn = createButton(state);
        expect(btn.classList.contains('explain-btn')).toBe(true);
      });
    });
  });

  describe('createExplanationBox', () => {
    test('should create box with emotion labels', () => {
      const emotions = [
        { label: 'joy', explanation: 'User is happy' },
        { label: 'excitement', explanation: 'Shows enthusiasm' }
      ];
      
      const box = createExplanationBox(emotions);
      
      expect(box.className).toBe('explanation-box');
      expect(box.innerHTML).toContain('joy');
      expect(box.innerHTML).toContain('User is happy');
      expect(box.innerHTML).toContain('excitement');
      expect(box.innerHTML).toContain('Shows enthusiasm');
    });

    test('should create box with header', () => {
      const emotions = [{ label: 'joy', explanation: 'Happy' }];
      const box = createExplanationBox(emotions);
      
      expect(box.innerHTML).toContain('Detected Emotions in Conversation');
      expect(box.innerHTML).toContain('explanation-header');
    });

    test('should create empty state for no emotions', () => {
      const box = createExplanationBox([]);
      
      expect(box.innerHTML).toContain('No emotions detected');
      expect(box.innerHTML).toContain('empty-state');
    });

    test('should create empty state for null', () => {
      const box = createExplanationBox(null);
      
      expect(box.innerHTML).toContain('No emotions detected');
    });

    test('should create empty state for undefined', () => {
      const box = createExplanationBox(undefined);
      
      expect(box.innerHTML).toContain('No emotions detected');
    });

    test('should create emotion cards for each emotion', () => {
      const emotions = [
        { label: 'joy', explanation: 'Explanation 1' },
        { label: 'sadness', explanation: 'Explanation 2' },
        { label: 'anger', explanation: 'Explanation 3' }
      ];
      
      const box = createExplanationBox(emotions);
      const cardCount = (box.innerHTML.match(/emotion-card/g) || []).length;
      
      expect(cardCount).toBe(3);
    });

    test('should render emotion data', () => {
      const emotions = [
        { label: 'Test Label', explanation: 'Test Explanation' }
      ];
      
      const box = createExplanationBox(emotions);
      
      expect(box.textContent).toContain('Test Label');
      expect(box.textContent).toContain('Test Explanation');
      expect(box.querySelector('.emotion-card')).toBeTruthy();
    });
  });
});
