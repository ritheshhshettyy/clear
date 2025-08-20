import React, { useState, useRef, useCallback } from 'react';
import './App.css';
import { Button } from './components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Input } from './components/ui/input';
import { ScrollArea } from './components/ui/scroll-area';
import { Separator } from './components/ui/separator';
import { 
  Upload, 
  Camera, 
  MessageCircle, 
  Shield, 
  Pill, 
  Heart,
  Bot,
  User,
  Send,
  Image as ImageIcon,
  Stethoscope,
  CheckCircle,
  AlertCircle
} from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [prediction, setPrediction] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [loading, setLoading] = useState(false);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [sessionId] = useState(() => Math.random().toString(36).substr(2, 9));
  const [chatLoading, setChatLoading] = useState(false);
  const [uploadedImage, setUploadedImage] = useState(null);
  const fileInputRef = useRef(null);

  const handleImageUpload = useCallback(async (file) => {
    if (!file || !file.type.startsWith('image/')) {
      alert('Please select a valid image file');
      return;
    }

    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);

      // Upload image and get prediction
      const predictionResponse = await axios.post(`${API}/predict`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      const predictionData = predictionResponse.data;
      setPrediction(predictionData);

      // Create image URL for display
      const imageUrl = URL.createObjectURL(file);
      setUploadedImage(imageUrl);

      // Get recommendations
      const recommendationsResponse = await axios.get(
        `${API}/recommendations/${predictionData.condition}`
      );
      setRecommendations(recommendationsResponse.data);

    } catch (error) {
      console.error('Error processing image:', error);
      alert('Failed to process image. Please try again.');
    } finally {
      setLoading(false);
    }
  }, []);

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      handleImageUpload(file);
    }
  };

  const handleDragOver = (event) => {
    event.preventDefault();
  };

  const handleDrop = (event) => {
    event.preventDefault();
    const file = event.dataTransfer.files[0];
    if (file) {
      handleImageUpload(file);
    }
  };

  const sendChatMessage = async () => {
    if (!chatInput.trim()) return;

    const userMessage = chatInput;
    setChatInput('');
    setChatMessages(prev => [...prev, { type: 'user', message: userMessage }]);
    setChatLoading(true);

    try {
      const response = await axios.post(`${API}/chat`, {
        message: userMessage,
        session_id: sessionId
      });

      setChatMessages(prev => [...prev, { 
        type: 'bot', 
        message: response.data.response 
      }]);
    } catch (error) {
      console.error('Chat error:', error);
      setChatMessages(prev => [...prev, { 
        type: 'bot', 
        message: 'Sorry, I encountered an error. Please try again.' 
      }]);
    } finally {
      setChatLoading(false);
    }
  };

  const handleKeyPress = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendChatMessage();
    }
  };

  const getConditionColor = (condition) => {
    const colors = {
      'Acne': 'bg-red-100 text-red-800',
      'Eczema': 'bg-blue-100 text-blue-800', 
      'Psoriasis': 'bg-purple-100 text-purple-800',
      'Rosacea': 'bg-pink-100 text-pink-800'
    };
    return colors[condition] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-green-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-sm border-b border-blue-100 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="p-2 bg-gradient-to-r from-blue-500 to-green-500 rounded-xl">
                <Stethoscope className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">ClearSkin Compass</h1>
                <p className="text-sm text-gray-600">AI-Powered Skin Health Analysis</p>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Badge variant="secondary" className="bg-green-100 text-green-800">
                <CheckCircle className="h-3 w-3 mr-1" />
                AI Ready
              </Badge>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* Main Analysis Section */}
          <div className="lg:col-span-2">
            <Card className="mb-8 shadow-lg border-0 bg-white/70 backdrop-blur-sm">
              <CardHeader className="text-center">
                <CardTitle className="text-2xl font-bold text-gray-800 flex items-center justify-center gap-3">
                  <Camera className="h-6 w-6 text-blue-600" />
                  Skin Condition Analysis
                </CardTitle>
                <p className="text-gray-600 mt-2">
                  Upload a clear photo of the affected skin area for AI analysis
                </p>
              </CardHeader>
              <CardContent>
                {!uploadedImage ? (
                  <div 
                    className="border-2 border-dashed border-blue-300 rounded-xl p-12 text-center hover:border-blue-400 transition-colors cursor-pointer bg-gradient-to-br from-blue-50 to-transparent"
                    onDragOver={handleDragOver}
                    onDrop={handleDrop}
                    onClick={() => fileInputRef.current?.click()}
                  >
                    <Upload className="h-16 w-16 text-blue-400 mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-gray-700 mb-2">
                      Drop your image here or click to browse
                    </h3>
                    <p className="text-gray-500 mb-4">
                      Supports JPG, PNG, WebP files up to 10MB
                    </p>
                    <Button className="bg-gradient-to-r from-blue-500 to-green-500 hover:from-blue-600 hover:to-green-600">
                      <ImageIcon className="h-4 w-4 mr-2" />
                      Select Image
                    </Button>
                    <input
                      type="file"
                      ref={fileInputRef}
                      onChange={handleFileSelect}
                      accept="image/*"
                      className="hidden"
                    />
                  </div>
                ) : (
                  <div className="space-y-6">
                    <div className="relative">
                      <img 
                        src={uploadedImage} 
                        alt="Uploaded skin condition" 
                        className="w-full max-w-md mx-auto rounded-lg shadow-md"
                      />
                    </div>
                    
                    {prediction && (
                      <div className="bg-gradient-to-r from-blue-50 to-green-50 rounded-xl p-6 border border-blue-200">
                        <div className="flex items-center justify-between mb-4">
                          <h3 className="text-lg font-semibold text-gray-800">Analysis Results</h3>
                          <Badge className={`px-3 py-1 ${getConditionColor(prediction.condition)}`}>
                            {prediction.condition}
                          </Badge>
                        </div>
                        <div className="grid grid-cols-2 gap-4">
                          <div className="text-center">
                            <p className="text-sm text-gray-600">Condition</p>
                            <p className="text-xl font-bold text-gray-800">{prediction.condition}</p>
                          </div>
                          <div className="text-center">
                            <p className="text-sm text-gray-600">Confidence</p>
                            <p className="text-xl font-bold text-blue-600">
                              {(prediction.confidence * 100).toFixed(1)}%
                            </p>
                          </div>
                        </div>
                      </div>
                    )}

                    <div className="flex gap-3">
                      <Button 
                        variant="outline" 
                        onClick={() => {
                          setUploadedImage(null);
                          setPrediction(null);
                          setRecommendations(null);
                        }}
                        className="flex-1"
                      >
                        Upload Another Image
                      </Button>
                    </div>
                  </div>
                )}

                {loading && (
                  <div className="text-center py-8">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
                    <p className="text-gray-600">Analyzing your image...</p>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Recommendations */}
            {recommendations && (
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader>
                  <CardTitle className="flex items-center gap-3">
                    <Heart className="h-5 w-5 text-red-500" />
                    Personalized Recommendations for {recommendations.condition}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <Tabs defaultValue="prevention" className="w-full">
                    <TabsList className="grid w-full grid-cols-3">
                      <TabsTrigger value="prevention" className="flex items-center gap-2">
                        <Shield className="h-4 w-4" />
                        Prevention
                      </TabsTrigger>
                      <TabsTrigger value="medicines" className="flex items-center gap-2">
                        <Pill className="h-4 w-4" />
                        Medicines
                      </TabsTrigger>
                      <TabsTrigger value="products" className="flex items-center gap-2">
                        <Heart className="h-4 w-4" />
                        Products
                      </TabsTrigger>
                    </TabsList>

                    <TabsContent value="prevention" className="mt-6">
                      <div className="space-y-4">
                        {recommendations.prevention_tips.map((tip, index) => (
                          <div key={index} className="bg-green-50 rounded-lg p-4 border border-green-200">
                            <p className="text-gray-800 font-medium mb-2">{tip.tip}</p>
                            <p className="text-sm text-green-700">Source: {tip.source}</p>
                          </div>
                        ))}
                      </div>
                    </TabsContent>

                    <TabsContent value="medicines" className="mt-6">
                      <div className="grid gap-4">
                        {recommendations.medicines.map((medicine, index) => (
                          <div key={index} className="bg-blue-50 rounded-lg p-4 border border-blue-200">
                            <h4 className="font-semibold text-blue-900 mb-2">{medicine.name}</h4>
                            <p className="text-gray-700 mb-2">{medicine.description}</p>
                            <p className="text-sm text-blue-700">
                              <strong>Usage:</strong> {medicine.usage}
                            </p>
                          </div>
                        ))}
                        <div className="bg-yellow-50 rounded-lg p-4 border border-yellow-200">
                          <div className="flex items-center gap-2 mb-2">
                            <AlertCircle className="h-5 w-5 text-yellow-600" />
                            <span className="font-semibold text-yellow-800">Important Notice</span>
                          </div>
                          <p className="text-yellow-800 text-sm">
                            Always consult with a healthcare provider or dermatologist before starting any new medication or treatment.
                          </p>
                        </div>
                      </div>
                    </TabsContent>

                    <TabsContent value="products" className="mt-6">
                      <div className="grid gap-4">
                        {recommendations.skincare_products.map((product, index) => (
                          <div key={index} className="bg-purple-50 rounded-lg p-4 border border-purple-200">
                            <div className="flex justify-between items-start mb-2">
                              <h4 className="font-semibold text-purple-900">{product.name}</h4>
                              <Badge variant="secondary" className="bg-purple-100 text-purple-700">
                                {product.brand}
                              </Badge>
                            </div>
                            <p className="text-gray-700 mb-2">{product.description}</p>
                            <div className="flex justify-between items-center">
                              <span className="text-sm text-purple-700 font-medium">{product.product_type}</span>
                              {product.price_range && (
                                <span className="text-sm text-green-600 font-semibold">{product.price_range}</span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </TabsContent>
                  </Tabs>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Chat Section */}
          <div className="lg:col-span-1">
            <Card className="h-[600px] flex flex-col shadow-lg border-0 bg-white/70 backdrop-blur-sm">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-3">
                  <Bot className="h-5 w-5 text-blue-600" />
                  Dr. SkinBot
                </CardTitle>
                <p className="text-sm text-gray-600">Your AI Dermatology Assistant</p>
              </CardHeader>
              
              <CardContent className="flex-1 flex flex-col p-0">
                <ScrollArea className="flex-1 px-4">
                  <div className="space-y-4 pb-4">
                    {chatMessages.length === 0 && (
                      <div className="text-center py-8">
                        <MessageCircle className="h-12 w-12 text-gray-300 mx-auto mb-4" />
                        <p className="text-gray-500 text-sm">
                          Ask me anything about skin health!
                        </p>
                      </div>
                    )}
                    
                    {chatMessages.map((msg, index) => (
                      <div key={index} className={`flex gap-3 ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`flex gap-3 max-w-[80%] ${msg.type === 'user' ? 'flex-row-reverse' : ''}`}>
                          <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                            msg.type === 'user' 
                              ? 'bg-blue-500' 
                              : 'bg-gradient-to-r from-green-500 to-blue-500'
                          }`}>
                            {msg.type === 'user' ? 
                              <User className="h-4 w-4 text-white" /> : 
                              <Bot className="h-4 w-4 text-white" />
                            }
                          </div>
                          <div className={`rounded-2xl px-4 py-3 ${
                            msg.type === 'user' 
                              ? 'bg-blue-500 text-white' 
                              : 'bg-gray-100 text-gray-800'
                          }`}>
                            <p className="text-sm leading-relaxed">{msg.message}</p>
                          </div>
                        </div>
                      </div>
                    ))}
                    
                    {chatLoading && (
                      <div className="flex gap-3 justify-start">
                        <div className="w-8 h-8 rounded-full bg-gradient-to-r from-green-500 to-blue-500 flex items-center justify-center">
                          <Bot className="h-4 w-4 text-white" />
                        </div>
                        <div className="bg-gray-100 rounded-2xl px-4 py-3">
                          <div className="flex space-x-1">
                            <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                            <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                            <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </ScrollArea>

                <Separator />
                
                <div className="p-4">
                  <div className="flex gap-2">
                    <Input
                      placeholder="Ask about skin conditions, treatments, or skincare..."
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      onKeyPress={handleKeyPress}
                      className="flex-1"
                    />
                    <Button 
                      onClick={sendChatMessage} 
                      disabled={!chatInput.trim() || chatLoading}
                      className="bg-gradient-to-r from-blue-500 to-green-500 hover:from-blue-600 hover:to-green-600"
                    >
                      <Send className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="bg-gray-900 text-white py-12 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <div className="flex items-center justify-center space-x-3 mb-4">
              <div className="p-2 bg-gradient-to-r from-blue-500 to-green-500 rounded-xl">
                <Stethoscope className="h-6 w-6 text-white" />
              </div>
              <h3 className="text-xl font-bold">ClearSkin Compass</h3>
            </div>
            <p className="text-gray-400 mb-4">
              AI-powered skin health analysis and personalized recommendations
            </p>
            <div className="flex items-center justify-center gap-2 text-sm text-gray-500">
              <AlertCircle className="h-4 w-4" />
              <span>This tool provides general information only. Always consult a healthcare professional for medical advice.</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;