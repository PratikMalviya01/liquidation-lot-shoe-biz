// mobile-app/src/screens/HomeScreen.tsx
import React from 'react';
import { StyleSheet, View, Text, ScrollView } from 'react-native';
import { Button, Card } from 'react-native-paper';

interface HomeScreenProps {
  navigation: any;
}

export default function HomeScreen({ navigation }: HomeScreenProps) {
  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>🔥 Liquidation Lot</Text>
        <Text style={styles.subtitle}>Shoe-Biz Scanner</Text>
        <Text style={styles.description}>
          Scan sneakers instantly to get live prices, sell scores, and cost suggestions!
        </Text>
      </View>

      <Button
        mode="contained"
        onPress={() => navigation.navigate('Camera')}
        style={styles.scanButton}
        contentStyle={styles.scanButtonContent}
      >
        📸 Scan Sneaker
      </Button>

      <Card style={styles.card}>
        <Card.Title title="✨ Features" titleStyle={styles.cardTitle} />
        <Card.Content>
          <View style={styles.feature}>
            <Text style={styles.featureIcon}>🔍</Text>
            <View style={styles.featureText}>
              <Text style={styles.featureTitle}>AI Identification</Text>
              <Text style={styles.featureDesc}>
                Automatically identify brand, model, and style code
              </Text>
            </View>
          </View>

          <View style={styles.feature}>
            <Text style={styles.featureIcon}>💰</Text>
            <View style={styles.featureText}>
              <Text style={styles.featureTitle}>Live Prices</Text>
              <Text style={styles.featureDesc}>
                Real-time prices from Amazon, Myntra, Flipkart, Ajio
              </Text>
            </View>
          </View>

          <View style={styles.feature}>
            <Text style={styles.featureIcon}>📊</Text>
            <View style={styles.featureText}>
              <Text style={styles.featureTitle}>Sell Score</Text>
              <Text style={styles.featureDesc}>
                City-based sell probability (0-10 scale)
              </Text>
            </View>
          </View>

          <View style={styles.feature}>
            <Text style={styles.featureIcon}>🎯</Text>
            <View style={styles.featureText}>
              <Text style={styles.featureTitle}>Cost Suggestion</Text>
              <Text style={styles.featureDesc}>
                Smart buying price range for 30-50% margin
              </Text>
            </View>
          </View>
        </Card.Content>
      </Card>

      <Card style={styles.card}>
        <Card.Title title="🚀 How It Works" titleStyle={styles.cardTitle} />
        <Card.Content>
          <View style={styles.step}>
            <Text style={styles.stepNumber}>1</Text>
            <Text style={styles.stepText}>
              Tap "Scan Sneaker" and capture 2 photos
            </Text>
          </View>
          <View style={styles.step}>
            <Text style={styles.stepNumber}>2</Text>
            <Text style={styles.stepText}>
              Photo 1: Side profile of the sneaker
            </Text>
          </View>
          <View style={styles.step}>
            <Text style={styles.stepNumber}>3</Text>
            <Text style={styles.stepText}>
              Photo 2: Size tag inside the shoe
            </Text>
          </View>
          <View style={styles.step}>
            <Text style={styles.stepNumber}>4</Text>
            <Text style={styles.stepText}>
              Get instant results with prices and recommendations!
            </Text>
          </View>
        </Card.Content>
      </Card>

      <Text style={styles.footer}>
        Phase 1 MVP - 100% Cost-Free ✅
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  header: {
    padding: 24,
    backgroundColor: '#4CAF50',
    alignItems: 'center',
  },
  title: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 20,
    color: '#fff',
    marginBottom: 16,
  },
  description: {
    fontSize: 14,
    color: '#fff',
    textAlign: 'center',
    opacity: 0.9,
  },
  scanButton: {
    margin: 24,
    backgroundColor: '#4CAF50',
  },
  scanButtonContent: {
    paddingVertical: 8,
  },
  card: {
    margin: 16,
    marginBottom: 8,
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  feature: {
    flexDirection: 'row',
    marginBottom: 20,
  },
  featureIcon: {
    fontSize: 32,
    marginRight: 16,
  },
  featureText: {
    flex: 1,
  },
  featureTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 4,
  },
  featureDesc: {
    fontSize: 14,
    color: '#666',
  },
  step: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
  },
  stepNumber: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#4CAF50',
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
    textAlign: 'center',
    lineHeight: 32,
    marginRight: 16,
  },
  stepText: {
    flex: 1,
    fontSize: 14,
    color: '#333',
  },
  footer: {
    textAlign: 'center',
    color: '#999',
    fontSize: 12,
    padding: 24,
  },
});
