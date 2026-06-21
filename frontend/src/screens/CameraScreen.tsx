// mobile-app/src/screens/CameraScreen.tsx
import React, { useState, useRef } from 'react';
import { StyleSheet, View, Text, TouchableOpacity, Alert, Image } from 'react-native';
import { CameraView, CameraType, useCameraPermissions } from 'expo-camera';
import { Button } from 'react-native-paper';
import * as ImagePicker from 'expo-image-picker';

type CaptureStep = 'profile' | 'tag' | 'complete';

interface CameraScreenProps {
  navigation: any;
  route: any;
}

export default function CameraScreen({ navigation, route }: CameraScreenProps) {
  const [facing, setFacing] = useState<CameraType>('back');
  const [permission, requestPermission] = useCameraPermissions();
  const [currentStep, setCurrentStep] = useState<CaptureStep>('profile');
  const [profileImage, setProfileImage] = useState<string | null>(null);
  const [tagImage, setTagImage] = useState<string | null>(null);
  const cameraRef = useRef<CameraView>(null);

  if (!permission) {
    // Camera permissions are still loading
    return (
      <View style={styles.container}>
        <Text>Loading camera...</Text>
      </View>
    );
  }

  if (!permission.granted) {
    // Camera permissions are not granted yet
    return (
      <View style={styles.container}>
        <Text style={styles.message}>We need your permission to use the camera</Text>
        <Button mode="contained" onPress={requestPermission}>
          Grant Permission
        </Button>
      </View>
    );
  }

  const takePicture = async () => {
    if (!cameraRef.current) {
      Alert.alert('Error', 'Camera not ready');
      return;
    }

    try {
      const photo = await cameraRef.current.takePictureAsync({
        quality: 0.8,
        base64: true,
      });

      if (!photo || !photo.base64) {
        Alert.alert('Error', 'Failed to capture image');
        return;
      }

      const base64Image = `data:image/jpeg;base64,${photo.base64}`;

      if (currentStep === 'profile') {
        setProfileImage(base64Image);
        setCurrentStep('tag');
      } else if (currentStep === 'tag') {
        setTagImage(base64Image);
        setCurrentStep('complete');
      }
    } catch (error) {
      console.error('Error taking picture:', error);
      Alert.alert('Error', 'Failed to capture photo');
    }
  };

  const pickImage = async () => {
    try {
      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ImagePicker.MediaTypeOptions.Images,
        allowsEditing: true,
        quality: 0.8,
        base64: true,
      });

      if (!result.canceled && result.assets[0].base64) {
        const base64Image = `data:image/jpeg;base64,${result.assets[0].base64}`;

        if (currentStep === 'profile') {
          setProfileImage(base64Image);
          setCurrentStep('tag');
        } else if (currentStep === 'tag') {
          setTagImage(base64Image);
          setCurrentStep('complete');
        }
      }
    } catch (error) {
      console.error('Error picking image:', error);
      Alert.alert('Error', 'Failed to pick image');
    }
  };

  const retakePhoto = () => {
    if (currentStep === 'tag') {
      setProfileImage(null);
      setCurrentStep('profile');
    } else if (currentStep === 'complete') {
      setTagImage(null);
      setCurrentStep('tag');
    }
  };

  const proceedToScan = () => {
    if (profileImage && tagImage) {
      // Navigate to ScanResultScreen with images
      navigation.navigate('ScanResult', {
        profileImage,
        tagImage,
      });
    } else {
      Alert.alert('Error', 'Please capture both images');
    }
  };

  const getInstructionText = () => {
    switch (currentStep) {
      case 'profile':
        return '📸 Step 1/2: Capture side profile of sneaker';
      case 'tag':
        return '🏷️ Step 2/2: Capture size tag inside shoe';
      case 'complete':
        return '✅ Photos captured! Review and proceed';
      default:
        return '';
    }
  };

  const getHintText = () => {
    switch (currentStep) {
      case 'profile':
        return 'Position sneaker sideways, ensure good lighting';
      case 'tag':
        return 'Open shoe and capture size tag clearly';
      case 'complete':
        return 'Ready to analyze your sneaker!';
      default:
        return '';
    }
  };

  if (currentStep === 'complete') {
    return (
      <View style={styles.container}>
        <View style={styles.header}>
          <Text style={styles.instructionText}>{getInstructionText()}</Text>
          <Text style={styles.hintText}>{getHintText()}</Text>
        </View>

        <View style={styles.previewContainer}>
          <View style={styles.previewBox}>
            <Text style={styles.previewLabel}>Profile Image:</Text>
            {profileImage && (
              <Image source={{ uri: profileImage }} style={styles.previewImage} />
            )}
          </View>

          <View style={styles.previewBox}>
            <Text style={styles.previewLabel}>Size Tag:</Text>
            {tagImage && (
              <Image source={{ uri: tagImage }} style={styles.previewImage} />
            )}
          </View>
        </View>

        <View style={styles.buttonContainer}>
          <Button
            mode="outlined"
            onPress={retakePhoto}
            style={styles.button}
          >
            Retake Size Tag
          </Button>
          <Button
            mode="contained"
            onPress={proceedToScan}
            style={styles.button}
          >
            Analyze Sneaker
          </Button>
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.instructionText}>{getInstructionText()}</Text>
        <Text style={styles.hintText}>{getHintText()}</Text>
      </View>

      <CameraView
        ref={cameraRef}
        style={styles.camera}
        facing={facing}
      >
        <View style={styles.cameraOverlay}>
          {/* Guideline box */}
          <View style={styles.guidelineBox}>
            <View style={styles.corner} style={[styles.corner, styles.topLeft]} />
            <View style={styles.corner} style={[styles.corner, styles.topRight]} />
            <View style={styles.corner} style={[styles.corner, styles.bottomLeft]} />
            <View style={styles.corner} style={[styles.corner, styles.bottomRight]} />
          </View>
        </View>
      </CameraView>

      <View style={styles.controls}>
        <View style={styles.buttonRow}>
          <Button
            mode="outlined"
            onPress={pickImage}
            style={styles.smallButton}
          >
            Gallery
          </Button>

          <TouchableOpacity style={styles.captureButton} onPress={takePicture}>
            <View style={styles.captureButtonInner} />
          </TouchableOpacity>

          {profileImage && (
            <Button
              mode="outlined"
              onPress={retakePhoto}
              style={styles.smallButton}
            >
              Retake
            </Button>
          )}
        </View>

        {profileImage && (
          <Text style={styles.progressText}>
            ✅ Step 1 complete. Now capture size tag.
          </Text>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
  },
  header: {
    padding: 20,
    backgroundColor: '#1a1a1a',
  },
  instructionText: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 8,
  },
  hintText: {
    fontSize: 14,
    color: '#aaa',
  },
  message: {
    textAlign: 'center',
    paddingBottom: 10,
    color: '#fff',
  },
  camera: {
    flex: 1,
  },
  cameraOverlay: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  guidelineBox: {
    width: '80%',
    height: '60%',
    position: 'relative',
  },
  corner: {
    position: 'absolute',
    width: 30,
    height: 30,
    borderColor: '#4CAF50',
    borderWidth: 3,
  },
  topLeft: {
    top: 0,
    left: 0,
    borderRightWidth: 0,
    borderBottomWidth: 0,
  },
  topRight: {
    top: 0,
    right: 0,
    borderLeftWidth: 0,
    borderBottomWidth: 0,
  },
  bottomLeft: {
    bottom: 0,
    left: 0,
    borderRightWidth: 0,
    borderTopWidth: 0,
  },
  bottomRight: {
    bottom: 0,
    right: 0,
    borderLeftWidth: 0,
    borderTopWidth: 0,
  },
  controls: {
    padding: 20,
    backgroundColor: '#1a1a1a',
  },
  buttonRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    alignItems: 'center',
    marginBottom: 10,
  },
  captureButton: {
    width: 70,
    height: 70,
    borderRadius: 35,
    backgroundColor: '#fff',
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 5,
    borderColor: '#4CAF50',
  },
  captureButtonInner: {
    width: 55,
    height: 55,
    borderRadius: 27.5,
    backgroundColor: '#4CAF50',
  },
  smallButton: {
    minWidth: 80,
  },
  button: {
    marginVertical: 8,
  },
  progressText: {
    color: '#4CAF50',
    textAlign: 'center',
    marginTop: 10,
    fontSize: 14,
  },
  previewContainer: {
    flex: 1,
    padding: 20,
  },
  previewBox: {
    flex: 1,
    marginBottom: 20,
  },
  previewLabel: {
    color: '#fff',
    fontSize: 16,
    marginBottom: 10,
  },
  previewImage: {
    flex: 1,
    borderRadius: 10,
    backgroundColor: '#333',
  },
  buttonContainer: {
    padding: 20,
    backgroundColor: '#1a1a1a',
  },
});
