# Contributing to Bluetooth Specification RAG

Thank you for your interest in contributing! This project is an educational proof-of-concept for querying Bluetooth specifications using RAG (Retrieval-Augmented Generation).

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR-USERNAME/bluetooth.git`
3. Create a new branch: `git checkout -b feature/your-feature-name`
4. Follow the setup instructions in the README.md

## Development Guidelines

### Code Style

- **Python**: Follow PEP 8 guidelines
- **JavaScript**: Use consistent formatting (Prettier recommended)
- Add comments for complex logic
- Keep functions focused and well-named

### Testing

- Test your changes locally before submitting
- Ensure the RAG pipeline works end-to-end:
  1. Spec extraction
  2. PDF download
  3. Processing
  4. Vector store loading
  5. API queries

### Commit Messages

Use clear, descriptive commit messages:
```
Add feature to filter specs by version
Fix PDF extraction for multi-column layouts
Update README installation instructions
```

## Areas for Contribution

We welcome contributions in these areas:

### 🐛 Bug Fixes
- PDF processing errors
- API edge cases
- Frontend UI issues

### ✨ Features
- Improved chunking strategies
- Support for additional embedding models
- Enhanced search filtering
- Better citation formatting
- Performance optimizations

### 📚 Documentation
- Improve setup instructions
- Add troubleshooting guides
- Create tutorials or examples
- Document architecture decisions

### 🧪 Testing
- Add unit tests
- Integration tests for the pipeline
- Test edge cases

## Pull Request Process

1. Update documentation if needed
2. Test your changes thoroughly
3. Submit a pull request with:
   - Clear description of changes
   - Reference to any related issues
   - Screenshots for UI changes

4. Wait for review and address feedback

## Questions?

Feel free to open an issue for:
- Bug reports
- Feature requests
- Questions about the codebase
- Discussion about improvements

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
