import React, { useState } from 'react';
import { ActivityIndicator, Alert, Modal, SafeAreaView, ScrollView, StatusBar, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as DocumentPicker from 'expo-document-picker';
import * as ImagePicker from 'expo-image-picker';
import * as Sharing from 'expo-sharing';
import { imagesToPdf, mergePdfs, splitPdf, rotatePdf, getPdfPageCount } from './src/pdfTools';

const RED = '#E34B4B';
const TOOLS = [
  ['compress', 'Compress PDF', 'contract-outline', false], ['merge', 'Merge PDF', 'git-merge-outline', true],
  ['split', 'Split PDF', 'cut-outline', true], ['images', 'Images to PDF', 'images-outline', true],
  ['rotate', 'Rotate PDF', 'sync-outline', true], ['reorder', 'Reorder pages', 'reorder-three-outline', false],
  ['pdfimages', 'PDF to images', 'image-outline', false], ['sign', 'Sign PDF', 'create-outline', false],
  ['watermark', 'Watermark', 'water-outline', false], ['scan', 'Document scan', 'scan-outline', false],
  ['ocr', 'OCR text', 'text-outline', false], ['protect', 'Protect PDF', 'lock-closed-outline', false],
];

export default function App() {
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState('Home');
  const [recent, setRecent] = useState([]);
  const [splitOpen, setSplitOpen] = useState(false);
  const [start, setStart] = useState('1');
  const [end, setEnd] = useState('2');

  const pickPdfs = async (multiple = false) => {
    const result = await DocumentPicker.getDocumentAsync({
      type: 'application/pdf', multiple, copyToCacheDirectory: true,
    });
    return result.canceled ? [] : (result.assets || []);
  };

  const saveAndShare = async (uri, title) => {
    setRecent(items => [{ uri, title, time: new Date().toLocaleString() }, ...items].slice(0, 20));
    setTab('Files');
    if (await Sharing.isAvailableAsync()) await Sharing.shareAsync(uri, { mimeType: 'application/pdf' });
    Alert.alert('PDF ready', `${title} is saved in SG PDF Editor.`);
  };

  const runTool = async id => {
    if (id === 'split') { setSplitOpen(true); return; }
    const tool = TOOLS.find(item => item[0] === id);
    if (!tool?.[3]) {
      Alert.alert('Coming soon', 'This tool is planned but is not implemented in this version.');
      return;
    }
    try {
      setBusy(true);
      if (id === 'images') {
        const result = await ImagePicker.launchImageLibraryAsync({
          mediaTypes: ['images'], allowsMultipleSelection: true, quality: 0.92,
        });
        if (!result.canceled && result.assets?.length) {
          const uri = await imagesToPdf(result.assets.map(asset => asset.uri));
          await saveAndShare(uri, 'Images converted to PDF');
        }
      } else if (id === 'merge') {
        const files = await pickPdfs(true);
        if (files.length < 2) {
          if (files.length) Alert.alert('Select at least two PDF files to merge.');
          return;
        }
        const uri = await mergePdfs(files.map(file => file.uri));
        await saveAndShare(uri, 'PDF files merged');
      } else if (id === 'rotate') {
        const files = await pickPdfs(false);
        if (files.length) {
          const uri = await rotatePdf(files[0].uri, 90);
          await saveAndShare(uri, 'PDF rotated by 90 degrees');
        }
      }
    } catch (error) {
      Alert.alert('PDF processing failed', error?.message || 'Please try another file.');
    } finally {
      setBusy(false);
    }
  };

  const splitSelectedPdf = async () => {
    setSplitOpen(false);
    try {
      setBusy(true);
      const files = await pickPdfs(false);
      if (!files.length) return;
      const pageCount = await getPdfPageCount(files[0].uri);
      const first = Math.max(1, Number.parseInt(start, 10) || 1);
      const last = Math.max(first, Number.parseInt(end, 10) || first);
      if (last > pageCount) {
        Alert.alert('Invalid page range', `This PDF contains ${pageCount} pages.`);
        return;
      }
      const outputs = await splitPdf(files[0].uri, [{ start: first, end: last }]);
      await saveAndShare(outputs[0], `Pages ${first}–${last} extracted`);
    } catch (error) {
      Alert.alert('Split failed', error?.message || 'Please try another file.');
    } finally {
      setBusy(false);
    }
  };

  const card = (item) => (
    <TouchableOpacity key={item[0]} onPress={() => runTool(item[0])} style={styles.toolCard} activeOpacity={0.8}>
      <View style={styles.toolIcon}><Ionicons name={item[2]} size={22} color={RED} /></View>
      <Text style={styles.toolTitle}>{item[1]}</Text>
      {!item[3] && <Text style={styles.comingSoon}>COMING SOON</Text>}
    </TouchableOpacity>
  );

  return (
    <SafeAreaView style={styles.safe}>
      <StatusBar barStyle="dark-content" backgroundColor="#F6F8FB" />
      <View style={styles.header}>
        <View style={styles.brandRow}>
          <View style={styles.logo}><Ionicons name="document-text" size={23} color="#FFFFFF" /></View>
          <View><Text style={styles.brand}>SG PDF Editor</Text><Text style={styles.subtitle}>Your documents, simplified</Text></View>
        </View>
        <TouchableOpacity style={styles.proButton} onPress={() => Alert.alert('SG PDF Editor Pro', 'Subscriptions will be enabled after Google Play Billing is integrated.')}>
          <Text style={styles.proText}>✦ Go Pro</Text>
        </TouchableOpacity>
      </View>

      <ScrollView contentContainerStyle={styles.content}>
        {tab === 'Home' ? (
          <>
            <View style={styles.hero}>
              <Text style={styles.eyebrow}>PDF TOOLKIT</Text>
              <Text style={styles.heroTitle}>Everything you need.{'\n'}One simple app.</Text>
              <Text style={styles.smallText}>Supported operations process your documents directly on your device.</Text>
            </View>
            <View style={styles.sectionRow}><Text style={styles.sectionTitle}>All PDF tools</Text><Text style={styles.smallText}>12 tools</Text></View>
            <View style={styles.grid}>{TOOLS.map(card)}</View>
            <Text style={styles.privacy}>Your selected files stay on your device for supported offline tools. Cloud processing is not connected yet.</Text>
          </>
        ) : (
          <>
            <Text style={styles.sectionTitle}>Recent files</Text>
            <Text style={styles.filesIntro}>Files created during this app session.</Text>
            {recent.length ? recent.map((file, index) => (
              <TouchableOpacity key={`${file.uri}-${index}`} style={styles.fileRow} onPress={() => Sharing.shareAsync(file.uri)}>
                <Ionicons name="document-text-outline" size={23} color={RED} />
                <View style={{ flex: 1 }}><Text style={styles.fileName}>{file.title}</Text><Text style={styles.fileTime}>{file.time}</Text></View>
                <Ionicons name="share-outline" size={18} color="#667085" />
              </TouchableOpacity>
            )) : <Text style={styles.empty}>No files yet. Your processed PDFs will appear here.</Text>}
          </>
        )}
        {busy && <View style={styles.loading}><ActivityIndicator color={RED} /><Text style={styles.loadingText}>Processing document…</Text></View>}
      </ScrollView>

      <View style={styles.bottomNav}>
        <TouchableOpacity onPress={() => setTab('Home')} style={styles.navItem}><Ionicons name="home" size={20} color={tab === 'Home' ? RED : '#667085'} /><Text style={[styles.navText, tab === 'Home' && styles.activeNav]}>Home</Text></TouchableOpacity>
        <TouchableOpacity onPress={() => setTab('Files')} style={styles.navItem}><Ionicons name="folder-outline" size={20} color={tab === 'Files' ? RED : '#667085'} /><Text style={[styles.navText, tab === 'Files' && styles.activeNav]}>Files</Text></TouchableOpacity>
        <TouchableOpacity onPress={() => Alert.alert('Settings', 'Settings will be added in a future update.')} style={styles.navItem}><Ionicons name="settings-outline" size={20} color="#667085" /><Text style={styles.navText}>Settings</Text></TouchableOpacity>
      </View>

      <Modal visible={splitOpen} transparent animationType="fade" onRequestClose={() => setSplitOpen(false)}>
        <View style={styles.overlay}><View style={styles.modal}>
          <Text style={styles.modalTitle}>Split PDF</Text><Text style={styles.smallText}>Choose the page range to extract.</Text>
          <View style={styles.rangeRow}>
            <View style={{ flex: 1 }}><Text style={styles.rangeLabel}>From page</Text><TextInput value={start} onChangeText={setStart} keyboardType="number-pad" style={styles.input} /></View>
            <View style={{ flex: 1 }}><Text style={styles.rangeLabel}>To page</Text><TextInput value={end} onChangeText={setEnd} keyboardType="number-pad" style={styles.input} /></View>
          </View>
          <TouchableOpacity onPress={splitSelectedPdf} style={styles.primaryButton}><Text style={styles.primaryButtonText}>Choose PDF and split</Text></TouchableOpacity>
          <TouchableOpacity onPress={() => setSplitOpen(false)} style={styles.cancelButton}><Text style={styles.smallText}>Cancel</Text></TouchableOpacity>
        </View></View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = {
  safe: { flex: 1, backgroundColor: '#F6F8FB' },
  header: { padding: 18, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  brandRow: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  logo: { backgroundColor: RED, padding: 10, borderRadius: 12 },
  brand: { fontSize: 19, fontWeight: '800', color: '#182230' },
  subtitle: { color: '#667085', fontSize: 11 },
  proButton: { backgroundColor: '#FFF0F0', padding: 10, borderRadius: 18 },
  proText: { color: RED, fontWeight: '800' },
  content: { padding: 18, paddingBottom: 28 },
  hero: { padding: 20, backgroundColor: '#FFF0EF', borderRadius: 20, marginBottom: 22 },
  eyebrow: { color: RED, fontWeight: '800', fontSize: 10, letterSpacing: 1.5 },
  heroTitle: { color: '#182230', fontSize: 25, lineHeight: 31, fontWeight: '800', marginTop: 8 },
  smallText: { color: '#667085', fontSize: 12, marginTop: 8 },
  sectionRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  sectionTitle: { color: '#182230', fontSize: 18, fontWeight: '800' },
  grid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between' },
  toolCard: { width: '31.5%', minHeight: 112, backgroundColor: '#FFFFFF', padding: 10, marginBottom: 10, borderRadius: 15, borderWidth: 1, borderColor: '#EFF1F5' },
  toolIcon: { backgroundColor: '#FFF0F0', width: 40, height: 40, borderRadius: 12, alignItems: 'center', justifyContent: 'center', marginBottom: 8 },
  toolTitle: { color: '#182230', fontSize: 11, fontWeight: '800' },
  comingSoon: { color: '#9A6A21', fontSize: 7, fontWeight: '800', marginTop: 5 },
  privacy: { color: '#3E6B55', fontSize: 10, backgroundColor: '#EAF7F0', padding: 12, borderRadius: 12, marginTop: 8 },
  filesIntro: { color: '#667085', fontSize: 12, marginVertical: 14 },
  fileRow: { flexDirection: 'row', gap: 12, alignItems: 'center', backgroundColor: '#FFFFFF', padding: 13, borderRadius: 13, marginBottom: 8 },
  fileName: { color: '#182230', fontWeight: '700', fontSize: 12 },
  fileTime: { color: '#667085', fontSize: 10, marginTop: 3 },
  empty: { color: '#667085', backgroundColor: '#FFFFFF', padding: 24, textAlign: 'center', borderRadius: 16 },
  loading: { flexDirection: 'row', gap: 10, padding: 14, backgroundColor: '#FFFFFF', borderRadius: 12, marginTop: 15, alignItems: 'center' },
  loadingText: { color: '#182230', fontSize: 12 },
  bottomNav: { flexDirection: 'row', justifyContent: 'space-around', backgroundColor: '#FFFFFF', borderTopWidth: 1, borderTopColor: '#E8ECF2', paddingVertical: 10 },
  navItem: { alignItems: 'center', gap: 3 },
  navText: { color: '#667085', fontSize: 10 },
  activeNav: { color: RED },
  overlay: { flex: 1, backgroundColor: 'rgba(16,24,40,0.45)', justifyContent: 'center', padding: 22 },
  modal: { backgroundColor: '#FFFFFF', borderRadius: 20, padding: 20 },
  modalTitle: { color: '#182230', fontWeight: '800', fontSize: 18 },
  rangeRow: { flexDirection: 'row', gap: 12, marginVertical: 18 },
  rangeLabel: { color: '#667085', fontSize: 11 },
  input: { borderWidth: 1, borderColor: '#E8ECF2', padding: 12, borderRadius: 10, marginTop: 5, color: '#182230' },
  primaryButton: { backgroundColor: RED, borderRadius: 12, padding: 14, alignItems: 'center' },
  primaryButtonText: { color: '#FFFFFF', fontWeight: '800' },
  cancelButton: { padding: 12, alignItems: 'center' },
};
