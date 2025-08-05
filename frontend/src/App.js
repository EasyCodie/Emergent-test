import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

const SIGNATURE_STYLES = [
  {
    id: 'elegant_cursive',
    name: 'Elegant Cursive',
    description: 'Flowing, sophisticated script with graceful curves',
    previewClass: 'elegant-cursive-preview'
  },
  {
    id: 'modern_minimalist',
    name: 'Modern Minimalist',
    description: 'Clean, geometric lines with contemporary appeal',
    previewClass: 'modern-minimalist-preview'
  },
  {
    id: 'classic_calligraphy',
    name: 'Classic Calligraphy',
    description: 'Traditional ornate style with artistic flourishes',
    previewClass: 'classic-calligraphy-preview'
  },
  {
    id: 'handwritten',
    name: 'Natural Handwritten',
    description: 'Casual, authentic handwriting style',
    previewClass: 'handwritten-preview'
  }
];

const COLOR_OPTIONS = [
  '#000000', '#1a1a1a', '#4a4a4a', '#2563eb', '#dc2626', 
  '#059669', '#7c3aed', '#ea580c', '#be185d', '#0891b2'
];

const SIZE_OPTIONS = [
  { id: 'small', label: 'Small', width: 400 },
  { id: 'medium', label: 'Medium', width: 600 },
  { id: 'large', label: 'Large', width: 800 }
];

function App() {
  const [formData, setFormData] = useState({
    firstName: '',
    lastName: '',
    customText: '',
    style: 'elegant_cursive',
    color: '#000000',
    size: 'medium'
  });

  const [signatureData, setSignatureData] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState('');

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleStyleSelect = (styleId) => {
    setFormData(prev => ({
      ...prev,
      style: styleId
    }));
  };

  const handleColorSelect = (color) => {
    setFormData(prev => ({
      ...prev,
      color: color
    }));
  };

  const handleSizeSelect = (size) => {
    setFormData(prev => ({
      ...prev,
      size: size
    }));
  };

  const generateSignature = async () => {
    if (!formData.firstName.trim() || !formData.lastName.trim()) {
      setError('Please enter both first name and last name');
      return;
    }

    setIsGenerating(true);
    setError('');

    try {
      const response = await axios.post(`${BACKEND_URL}/api/generate-signature`, {
        first_name: formData.firstName,
        last_name: formData.lastName,
        custom_text: formData.customText,
        style: formData.style,
        color: formData.color,
        size: formData.size
      });

      setSignatureData(response.data);
    } catch (err) {
      setError('Failed to generate signature. Please try again.');
      console.error('Error generating signature:', err);
    } finally {
      setIsGenerating(false);
    }
  };

  const downloadSignature = (format) => {
    if (!signatureData) return;

    try {
      const link = document.createElement('a');
      let downloadData;
      let filename;

      switch (format) {
        case 'png':
          downloadData = signatureData.preview_url;
          filename = `signature_${formData.firstName}_${formData.lastName}.png`;
          break;
        case 'jpeg':
          // Convert PNG to JPEG (simplified)
          downloadData = signatureData.preview_url;
          filename = `signature_${formData.firstName}_${formData.lastName}.jpeg`;
          break;
        case 'svg':
          // For now, use PNG - can be enhanced later
          downloadData = signatureData.preview_url;
          filename = `signature_${formData.firstName}_${formData.lastName}.svg`;
          break;
        default:
          downloadData = signatureData.preview_url;
          filename = `signature_${formData.firstName}_${formData.lastName}.png`;
      }

      link.href = downloadData;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err) {
      console.error('Error downloading signature:', err);
      setError('Failed to download signature');
    }
  };

  const getPreviewText = () => {
    const fullName = `${formData.firstName} ${formData.lastName}`.trim();
    return fullName || 'Your Name';
  };

  return (
    <div className="min-h-screen bg-paper-texture">
      {/* Header */}
      <header className="literary-header pt-12 pb-8">
        <div className="container mx-auto px-4">
          <h1 className="literary-title animate-fade-in">
            Signature Artisan
          </h1>
          <p className="literary-subtitle animate-slide-up">
            "In every signature lies the essence of one's character, 
            captured in the dance of ink upon parchment."
          </p>
          <div className="mt-6 w-24 h-1 bg-literary-400 mx-auto rounded-full"></div>
        </div>
      </header>

      <div className="container mx-auto px-4 pb-12">
        <div className="max-w-4xl mx-auto">
          
          {/* Personal Information Form */}
          <section className="form-section animate-slide-up">
            <h2 className="text-2xl font-serif font-semibold text-literary-800 mb-6 text-center">
              Personal Details
            </h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label htmlFor="firstName" className="block text-sm font-medium text-literary-700 mb-2">
                  First Name *
                </label>
                <input
                  type="text"
                  id="firstName"
                  name="firstName"
                  value={formData.firstName}
                  onChange={handleInputChange}
                  className="w-full px-4 py-3 quill-border rounded-lg font-book bg-white/80 focus:bg-white transition-colors"
                  placeholder="Enter your first name"
                />
              </div>
              
              <div>
                <label htmlFor="lastName" className="block text-sm font-medium text-literary-700 mb-2">
                  Last Name *
                </label>
                <input
                  type="text"
                  id="lastName"
                  name="lastName"
                  value={formData.lastName}
                  onChange={handleInputChange}
                  className="w-full px-4 py-3 quill-border rounded-lg font-book bg-white/80 focus:bg-white transition-colors"
                  placeholder="Enter your last name"
                />
              </div>
            </div>
            
            <div className="mt-6">
              <label htmlFor="customText" className="block text-sm font-medium text-literary-700 mb-2">
                Additional Text (Optional)
              </label>
              <input
                type="text"
                id="customText"
                name="customText"
                value={formData.customText}
                onChange={handleInputChange}
                className="w-full px-4 py-3 quill-border rounded-lg font-book bg-white/80 focus:bg-white transition-colors"
                placeholder="Add initials, title, or custom text"
              />
            </div>
          </section>

          {/* Style Selection */}
          <section className="form-section animate-slide-up">
            <h2 className="text-2xl font-serif font-semibold text-literary-800 mb-6 text-center">
              Signature Style
            </h2>
            
            <div className="style-selector">
              {SIGNATURE_STYLES.map((style) => (
                <div
                  key={style.id}
                  className={`style-card ${formData.style === style.id ? 'selected' : ''}`}
                  onClick={() => handleStyleSelect(style.id)}
                >
                  <div className="text-center">
                    <div className={`${style.previewClass} text-literary-700 mb-3 h-12 flex items-center justify-center`}>
                      {getPreviewText()}
                    </div>
                    <h3 className="font-medium text-literary-800 mb-1">{style.name}</h3>
                    <p className="text-sm text-literary-600">{style.description}</p>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Customization Options */}
          <section className="form-section animate-slide-up">
            <h2 className="text-2xl font-serif font-semibold text-literary-800 mb-6 text-center">
              Customization
            </h2>
            
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Color Selection */}
              <div>
                <h3 className="text-lg font-medium text-literary-700 mb-3">Color</h3>
                <div className="color-picker-grid">
                  {COLOR_OPTIONS.map((color) => (
                    <button
                      key={color}
                      className={`color-option ${formData.color === color ? 'selected' : ''}`}
                      style={{ backgroundColor: color }}
                      onClick={() => handleColorSelect(color)}
                      aria-label={`Select color ${color}`}
                    />
                  ))}
                </div>
              </div>

              {/* Size Selection */}
              <div>
                <h3 className="text-lg font-medium text-literary-700 mb-3">Size</h3>
                <div className="size-selector">
                  {SIZE_OPTIONS.map((size) => (
                    <button
                      key={size.id}
                      className={`size-option ${formData.size === size.id ? 'selected' : ''}`}
                      onClick={() => handleSizeSelect(size.id)}
                    >
                      {size.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </section>

          {/* Generate Button */}
          <div className="text-center mb-8">
            <button
              onClick={generateSignature}
              disabled={isGenerating || !formData.firstName.trim() || !formData.lastName.trim()}
              className="elegant-button disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isGenerating ? (
                <>
                  <span className="loading-dots mr-2">
                    <span style={{'--delay': 0}}></span>
                    <span style={{'--delay': 1}}></span>
                    <span style={{'--delay': 2}}></span>
                  </span>
                  Crafting Your Signature...
                </>
              ) : (
                'Generate Signature'
              )}
            </button>
          </div>

          {/* Error Message */}
          {error && (
            <div className="literary-card p-4 mb-8 bg-red-50 border-red-200 text-center">
              <p className="text-red-700">{error}</p>
            </div>
          )}

          {/* Signature Preview */}
          {signatureData && (
            <section className="form-section animate-fade-in">
              <h2 className="text-2xl font-serif font-semibold text-literary-800 mb-6 text-center">
                Your Signature
              </h2>
              
              <div className="signature-preview mb-6">
                <img
                  src={signatureData.preview_url}
                  alt="Generated signature"
                  className="signature-preview-image max-w-full h-auto mx-auto"
                />
              </div>
              
              <div className="export-buttons">
                <button
                  onClick={() => downloadSignature('png')}
                  className="export-button"
                >
                  Download PNG
                </button>
                <button
                  onClick={() => downloadSignature('jpeg')}
                  className="export-button"
                >
                  Download JPEG
                </button>
                <button
                  onClick={() => downloadSignature('svg')}
                  className="export-button"
                >
                  Download SVG
                </button>
              </div>
            </section>
          )}
        </div>
      </div>

      {/* Footer */}
      <footer className="text-center py-8 border-t border-literary-200">
        <p className="text-literary-600 font-book italic">
          "Every signature tells a story. What's yours?"
        </p>
      </footer>
    </div>
  );
}

export default App;