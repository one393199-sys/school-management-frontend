import React, { useState, useEffect } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [schools, setSchools] = useState([]);
  const [loading, setLoading] = useState(false);
  const [userLocation, setUserLocation] = useState({ lat: 28.0, lng: 77.23 });
  const [newSchool, setNewSchool] = useState({
    name: '',
    address: '',
    latitude: '',
    longitude: ''
  });
  const [addingSchool, setAddingSchool] = useState(false);
  const [message, setMessage] = useState('');
  const [activeTab, setActiveTab] = useState('list');

  // Fetch schools sorted by proximity
  const fetchSchools = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API}/listSchools?lat=${userLocation.lat}&lng=${userLocation.lng}`);
      setSchools(response.data);
      setMessage(`Found ${response.data.length} schools sorted by proximity`);
    } catch (error) {
      console.error('Error fetching schools:', error);
      setMessage('Error fetching schools: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  // Add new school
  const addSchool = async (e) => {
    e.preventDefault();
    setAddingSchool(true);
    
    try {
      const schoolData = {
        name: newSchool.name,
        address: newSchool.address,
        latitude: parseFloat(newSchool.latitude),
        longitude: parseFloat(newSchool.longitude)
      };

      const response = await axios.post(`${API}/addSchool`, schoolData);
      setMessage(`School "${response.data.name}" added successfully!`);
      setNewSchool({ name: '', address: '', latitude: '', longitude: '' });
      
      // Refresh the schools list
      if (activeTab === 'list') {
        fetchSchools();
      }
    } catch (error) {
      console.error('Error adding school:', error);
      setMessage('Error adding school: ' + (error.response?.data?.detail || error.message));
    } finally {
      setAddingSchool(false);
    }
  };

  // Get user's current location
  const getCurrentLocation = () => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setUserLocation({
            lat: position.coords.latitude,
            lng: position.coords.longitude
          });
          setMessage('Location updated successfully!');
        },
        (error) => {
          setMessage('Error getting location: ' + error.message);
        }
      );
    } else {
      setMessage('Geolocation is not supported by this browser');
    }
  };

  // Load schools on component mount and when user location changes
  useEffect(() => {
    if (activeTab === 'list') {
      fetchSchools();
    }
  }, [userLocation, activeTab]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">School Management System</h1>
          <p className="text-gray-600">Manage schools and find them by proximity</p>
        </div>

        {/* Tab Navigation */}
        <div className="flex justify-center mb-6">
          <div className="bg-white rounded-lg p-1 shadow-md">
            <button
              onClick={() => setActiveTab('list')}
              className={`px-6 py-3 rounded-md font-medium transition-colors ${
                activeTab === 'list'
                  ? 'bg-blue-500 text-white shadow-md'
                  : 'text-gray-600 hover:text-blue-500'
              }`}
            >
              List Schools
            </button>
            <button
              onClick={() => setActiveTab('add')}
              className={`px-6 py-3 rounded-md font-medium transition-colors ${
                activeTab === 'add'
                  ? 'bg-blue-500 text-white shadow-md'
                  : 'text-gray-600 hover:text-blue-500'
              }`}
            >
              Add School
            </button>
          </div>
        </div>

        {/* Message Display */}
        {message && (
          <div className="max-w-2xl mx-auto mb-6">
            <div className={`p-4 rounded-lg ${
              message.includes('Error') ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'
            }`}>
              {message}
            </div>
          </div>
        )}

        {/* List Schools Tab */}
        {activeTab === 'list' && (
          <div className="max-w-4xl mx-auto">
            {/* Location Controls */}
            <div className="bg-white rounded-lg shadow-md p-6 mb-6">
              <h2 className="text-xl font-semibold text-gray-800 mb-4">Your Location</h2>
              <div className="flex flex-wrap gap-4 items-end">
                <div className="flex-1 min-w-32">
                  <label className="block text-sm font-medium text-gray-600 mb-2">Latitude</label>
                  <input
                    type="number"
                    step="any"
                    value={userLocation.lat}
                    onChange={(e) => setUserLocation(prev => ({ ...prev, lat: parseFloat(e.target.value) || 0 }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div className="flex-1 min-w-32">
                  <label className="block text-sm font-medium text-gray-600 mb-2">Longitude</label>
                  <input
                    type="number"
                    step="any"
                    value={userLocation.lng}
                    onChange={(e) => setUserLocation(prev => ({ ...prev, lng: parseFloat(e.target.value) || 0 }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <button
                  onClick={getCurrentLocation}
                  className="px-4 py-2 bg-green-500 text-white rounded-md hover:bg-green-600 transition-colors"
                >
                  Use Current Location
                </button>
                <button
                  onClick={fetchSchools}
                  disabled={loading}
                  className="px-4 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 transition-colors disabled:opacity-50"
                >
                  {loading ? 'Loading...' : 'Refresh Schools'}
                </button>
              </div>
            </div>

            {/* Schools List */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-xl font-semibold text-gray-800 mb-4">Schools Near You</h2>
              {loading ? (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
                  <p className="mt-2 text-gray-600">Loading schools...</p>
                </div>
              ) : schools.length > 0 ? (
                <div className="space-y-4">
                  {schools.map((school, index) => (
                    <div key={school.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-2">
                            <span className="bg-blue-500 text-white text-xs font-bold px-2 py-1 rounded">
                              #{index + 1}
                            </span>
                            <h3 className="text-lg font-semibold text-gray-800">{school.name}</h3>
                          </div>
                          <p className="text-gray-600 mb-2">{school.address}</p>
                          <div className="flex flex-wrap gap-4 text-sm text-gray-500">
                            <span>Lat: {school.latitude}</span>
                            <span>Lng: {school.longitude}</span>
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-medium">
                            {school.distance} km away
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8">
                  <p className="text-gray-500">No schools found. Add some schools first!</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Add School Tab */}
        {activeTab === 'add' && (
          <div className="max-w-2xl mx-auto">
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-xl font-semibold text-gray-800 mb-6">Add New School</h2>
              <form onSubmit={addSchool} className="space-y-6">
                <div>
                  <label className="block text-sm font-medium text-gray-600 mb-2">School Name</label>
                  <input
                    type="text"
                    required
                    value={newSchool.name}
                    onChange={(e) => setNewSchool(prev => ({ ...prev, name: e.target.value }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="Enter school name"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-600 mb-2">Address</label>
                  <input
                    type="text"
                    required
                    value={newSchool.address}
                    onChange={(e) => setNewSchool(prev => ({ ...prev, address: e.target.value }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="Enter school address"
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-600 mb-2">Latitude</label>
                    <input
                      type="number"
                      step="any"
                      required
                      value={newSchool.latitude}
                      onChange={(e) => setNewSchool(prev => ({ ...prev, latitude: e.target.value }))}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      placeholder="e.g., 28.7041"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-600 mb-2">Longitude</label>
                    <input
                      type="number"
                      step="any"
                      required
                      value={newSchool.longitude}
                      onChange={(e) => setNewSchool(prev => ({ ...prev, longitude: e.target.value }))}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                      placeholder="e.g., 77.1025"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={addingSchool}
                  className="w-full px-4 py-3 bg-blue-500 text-white rounded-md hover:bg-blue-600 transition-colors disabled:opacity-50 font-medium"
                >
                  {addingSchool ? 'Adding School...' : 'Add School'}
                </button>
              </form>
            </div>

            {/* Sample Data */}
            <div className="mt-6 bg-gray-50 rounded-lg p-4">
              <h3 className="font-medium text-gray-700 mb-2">Sample School Data:</h3>
              <div className="text-sm text-gray-600 space-y-1">
                <p><strong>Delhi Public School:</strong> New Delhi, India (28.7041, 77.1025)</p>
                <p><strong>Modern School:</strong> Mumbai, India (19.0760, 72.8777)</p>
                <p><strong>Kendriya Vidyalaya:</strong> Bangalore, India (12.9716, 77.5946)</p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;