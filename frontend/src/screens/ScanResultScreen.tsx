// mobile-app/src/screens/ScanResultScreen.tsx
import React, { useState, useEffect } from 'react';
import {
  StyleSheet,
  View,
  Text,
  ScrollView,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { Card, Button, Divider } from 'react-native-paper';
import { scanSneaker } from '../services/api';

interface ScanResultScreenProps {
  navigation: any;
  route: any;
}

interface ScanResult {
  brand: string;
  model: string;
  colorway: string;
  style_code: string;
  full_name: string;
  identification_confidence: number;
  ocr_confidence: number;
  sell_score: number;
  sell_score_breakdown: {
    trend_interest: number;
    city_affinity: number;
    price_availability: number;
    affordability: number;
  };
  trend_score: number;
  trend_description: string;
  live_prices: {
    amazon: number;
    myntra: number;
    flipkart: number;
    ajio: number;
  };
  min_price: number;
  price_sources: string[];
  suggested_cost_lower: number;
  suggested_cost_upper: number;
  expected_profit_lower: number;
  expected_profit_upper: number;
  margin_percentage: string;
  recommendation: string;
  recommendation_color: string;
  processing_time_seconds: number;
}

export default function ScanResultScreen({ navigation, route }: ScanResultScreenProps) {
  const { profileImage, tagImage } = route.params;
  const [loading, setLoading] = useState(true);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    performScan();
  }, []);

  const performScan = async () => {
    try {
      setLoading(true);
      setError(null);

      // Get user's city from AsyncStorage (TODO: implement profile)
      const userCity = 'Indore'; // Hardcoded for now

      const scanResult = await scanSneaker(profileImage, tagImage, userCity);
      setResult(scanResult);
    } catch (err: any) {
      console.error('Scan error:', err);
      setError(err.message || 'Failed to scan sneaker');
      Alert.alert('Error', 'Failed to analyze sneaker. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const getScoreColor = (score: number): string => {
    if (score >= 8.5) return '#4CAF50'; // Green
    if (score >= 6.0) return '#8BC34A'; // Light green
    if (score >= 4.0) return '#FFC107'; // Yellow
    return '#F44336'; // Red
  };

  const getRecommendationColor = (color: string): string => {
    switch (color) {
      case 'green':
        return '#4CAF50';
      case 'lightgreen':
        return '#8BC34A';
      case 'yellow':
        return '#FFC107';
      case 'red':
        return '#F44336';
      default:
        return '#757575';
    }
  };

  if (loading) {
    return (
      <View style={styles.container}>
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#4CAF50" />
          <Text style={styles.loadingText}>Analyzing sneaker...</Text>
          <Text style={styles.loadingSubtext}>
            This may take 5-10 seconds
          </Text>
        </View>
      </View>
    );
  }

  if (error || !result) {
    return (
      <View style={styles.container}>
        <View style={styles.errorContainer}>
          <Text style={styles.errorText}>❌ {error || 'No results'}</Text>
          <Button mode="contained" onPress={performScan} style={styles.retryButton}>
            Retry Scan
          </Button>
          <Button
            mode="outlined"
            onPress={() => navigation.goBack()}
            style={styles.retryButton}
          >
            Take New Photos
          </Button>
        </View>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container}>
      {/* Sneaker Details Card */}
      <Card style={styles.card}>
        <Card.Title title="Sneaker Details" titleStyle={styles.cardTitle} />
        <Card.Content>
          <Text style={styles.sneakerName}>{result.full_name}</Text>
          <View style={styles.detailRow}>
            <Text style={styles.label}>Brand:</Text>
            <Text style={styles.value}>{result.brand}</Text>
          </View>
          <View style={styles.detailRow}>
            <Text style={styles.label}>Model:</Text>
            <Text style={styles.value}>{result.model}</Text>
          </View>
          {result.colorway && (
            <View style={styles.detailRow}>
              <Text style={styles.label}>Colorway:</Text>
              <Text style={styles.value}>{result.colorway}</Text>
            </View>
          )}
          {result.style_code && (
            <View style={styles.detailRow}>
              <Text style={styles.label}>Style Code:</Text>
              <Text style={styles.valueHighlight}>{result.style_code}</Text>
            </View>
          )}
          <View style={styles.detailRow}>
            <Text style={styles.label}>Confidence:</Text>
            <Text style={styles.value}>
              {(result.identification_confidence * 100).toFixed(0)}%
            </Text>
          </View>
        </Card.Content>
      </Card>

      {/* Sell Score Card */}
      <Card style={styles.card}>
        <Card.Title title="Sell Score" titleStyle={styles.cardTitle} />
        <Card.Content>
          <View style={styles.scoreContainer}>
            <View
              style={[
                styles.scoreCircle,
                { borderColor: getScoreColor(result.sell_score) },
              ]}
            >
              <Text
                style={[
                  styles.scoreText,
                  { color: getScoreColor(result.sell_score) },
                ]}
              >
                {result.sell_score.toFixed(1)}
              </Text>
              <Text style={styles.scoreLabel}>/ 10</Text>
            </View>
          </View>

          <Divider style={styles.divider} />

          <Text style={styles.breakdownTitle}>Score Breakdown:</Text>
          <View style={styles.breakdownItem}>
            <Text style={styles.breakdownLabel}>Trend Interest:</Text>
            <Text style={styles.breakdownValue}>
              {result.sell_score_breakdown.trend_interest.toFixed(1)}/10
            </Text>
          </View>
          <View style={styles.breakdownItem}>
            <Text style={styles.breakdownLabel}>City Affinity (Indore):</Text>
            <Text style={styles.breakdownValue}>
              {result.sell_score_breakdown.city_affinity.toFixed(1)}/10
            </Text>
          </View>
          <View style={styles.breakdownItem}>
            <Text style={styles.breakdownLabel}>Price Availability:</Text>
            <Text style={styles.breakdownValue}>
              {result.sell_score_breakdown.price_availability.toFixed(1)}/10
            </Text>
          </View>
          <View style={styles.breakdownItem}>
            <Text style={styles.breakdownLabel}>Affordability:</Text>
            <Text style={styles.breakdownValue}>
              {result.sell_score_breakdown.affordability.toFixed(1)}/10
            </Text>
          </View>
        </Card.Content>
      </Card>

      {/* Live Prices Card */}
      <Card style={styles.card}>
        <Card.Title title="💰 Live Prices" titleStyle={styles.cardTitle} />
        <Card.Content>
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Amazon:</Text>
            <Text style={styles.priceValue}>₹{result.live_prices.amazon.toFixed(0)}</Text>
          </View>
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Myntra:</Text>
            <Text style={styles.priceValue}>₹{result.live_prices.myntra.toFixed(0)}</Text>
          </View>
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Flipkart:</Text>
            <Text style={styles.priceValue}>₹{result.live_prices.flipkart.toFixed(0)}</Text>
          </View>
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Ajio:</Text>
            <Text style={styles.priceValue}>₹{result.live_prices.ajio.toFixed(0)}</Text>
          </View>

          <Divider style={styles.divider} />

          <View style={[styles.priceRow, styles.minPriceRow]}>
            <Text style={styles.minPriceLabel}>Minimum Price:</Text>
            <Text style={styles.minPriceValue}>₹{result.min_price.toFixed(0)}</Text>
          </View>
        </Card.Content>
      </Card>

      {/* Cost Suggestion Card */}
      <Card style={styles.card}>
        <Card.Title title="🎯 Buying Recommendation" titleStyle={styles.cardTitle} />
        <Card.Content>
          <View
            style={[
              styles.recommendationBanner,
              { backgroundColor: getRecommendationColor(result.recommendation_color) },
            ]}
          >
            <Text style={styles.recommendationText}>{result.recommendation}</Text>
          </View>

          <Divider style={styles.divider} />

          <View style={styles.costSuggestion}>
            <Text style={styles.costLabel}>Suggested Buy Price Range:</Text>
            <Text style={styles.costRange}>
              ₹{result.suggested_cost_lower.toFixed(0)} - ₹
              {result.suggested_cost_upper.toFixed(0)}
            </Text>
          </View>

          <View style={styles.profitInfo}>
            <Text style={styles.profitLabel}>Expected Profit:</Text>
            <Text style={styles.profitValue}>
              ₹{result.expected_profit_lower.toFixed(0)} - ₹
              {result.expected_profit_upper.toFixed(0)}
            </Text>
          </View>

          <View style={styles.marginInfo}>
            <Text style={styles.marginLabel}>Target Margin:</Text>
            <Text style={styles.marginValue}>{result.margin_percentage}</Text>
          </View>
        </Card.Content>
      </Card>

      {/* Action Buttons */}
      <View style={styles.actionButtons}>
        <Button
          mode="outlined"
          onPress={() => navigation.navigate('Camera')}
          style={styles.actionButton}
        >
          Scan Another
        </Button>
        <Button
          mode="contained"
          onPress={() => Alert.alert('Coming Soon', 'Save to history feature coming soon!')}
          style={styles.actionButton}
        >
          Save to History
        </Button>
      </View>

      {/* Processing Time */}
      <Text style={styles.footer}>
        Processed in {result.processing_time_seconds.toFixed(2)}s
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  loadingText: {
    marginTop: 20,
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333',
  },
  loadingSubtext: {
    marginTop: 8,
    fontSize: 14,
    color: '#666',
  },
  errorContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  errorText: {
    fontSize: 16,
    color: '#F44336',
    textAlign: 'center',
    marginBottom: 20,
  },
  retryButton: {
    marginTop: 10,
    minWidth: 200,
  },
  card: {
    margin: 16,
    marginBottom: 8,
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  sneakerName: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 16,
  },
  detailRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 8,
  },
  label: {
    fontSize: 14,
    color: '#666',
  },
  value: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
  },
  valueHighlight: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  scoreContainer: {
    alignItems: 'center',
    paddingVertical: 20,
  },
  scoreCircle: {
    width: 120,
    height: 120,
    borderRadius: 60,
    borderWidth: 8,
    justifyContent: 'center',
    alignItems: 'center',
  },
  scoreText: {
    fontSize: 36,
    fontWeight: 'bold',
  },
  scoreLabel: {
    fontSize: 14,
    color: '#666',
  },
  divider: {
    marginVertical: 16,
  },
  breakdownTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 12,
    color: '#333',
  },
  breakdownItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 6,
  },
  breakdownLabel: {
    fontSize: 14,
    color: '#666',
  },
  breakdownValue: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
  },
  priceRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 8,
  },
  priceLabel: {
    fontSize: 14,
    color: '#666',
  },
  priceValue: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
  },
  minPriceRow: {
    paddingVertical: 12,
  },
  minPriceLabel: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#333',
  },
  minPriceValue: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  recommendationBanner: {
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
  },
  recommendationText: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#fff',
    textAlign: 'center',
  },
  costSuggestion: {
    alignItems: 'center',
    paddingVertical: 12,
  },
  costLabel: {
    fontSize: 14,
    color: '#666',
    marginBottom: 8,
  },
  costRange: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  profitInfo: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 8,
  },
  profitLabel: {
    fontSize: 14,
    color: '#666',
  },
  profitValue: {
    fontSize: 14,
    fontWeight: '600',
    color: '#4CAF50',
  },
  marginInfo: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 8,
  },
  marginLabel: {
    fontSize: 14,
    color: '#666',
  },
  marginValue: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
  },
  actionButtons: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    padding: 16,
  },
  actionButton: {
    flex: 1,
    marginHorizontal: 8,
  },
  footer: {
    textAlign: 'center',
    color: '#999',
    fontSize: 12,
    paddingBottom: 20,
  },
});
