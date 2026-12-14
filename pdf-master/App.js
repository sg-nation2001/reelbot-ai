import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator, Alert, BackHandler, Dimensions, Image, KeyboardAvoidingView, PixelRatio,
  Modal, Platform, Pressable, SafeAreaView, ScrollView, StatusBar, StyleSheet,
  Text, TextInput, View
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as DocumentPicker from 'expo-document-picker';
import * as ImagePicker from 'expo-image-picker';
import * as FileSystem from 'expo-file-system/legacy';
import * as Sharing from 'expo-sharing';
import Storage from 'expo-sqlite/kv-store';
import Pdf from 'react-native-pdf';
import {
  addImageOverlay, addPageNumbers, addWatermark, coverAndReplace, deletePage,
  drawHighlight, drawTextOverlay, extractPdfTextPage, fillFormField, imagesToPdf, insertBlankPage,
  listFormFields, mergePdfs, reorderPages, replaceAllPdfText, replacePdfTextBlock, rotatePdf, splitPdf
} from './src/pdfTools';

const LIGHT_THEME = {
  bg: '#F6F7F9', panel: '#FFFFFF', card: '#FFFFFF', card2: '#F1F3F6',
  line: '#E3E7ED', text: '#202633', muted: '#657184', faint: '#8993A2',
  red: '#E94F5D', orange: '#E9783D', green: '#169B78', blue: '#347FC6', yellow: '#C18A19',
  hero: '#FFFFFF', proBg: '#FFF0E7', badgeBg: '#FDECEF', pdfStage: '#E9EDF2',
  overlay: 'rgba(255,255,255,0.86)'
};
const DARK_THEME = {
  bg: '#0B0D12', panel: '#141923', card: '#191F2B', card2: '#202837',
  line: '#293244', text: '#F5F7FB', muted: '#9AA5B6', faint: '#687386',
  red: '#FA4D58', orange: '#FF8B52', green: '#43D6A0', blue: '#55B7F4', yellow: '#F7CA58',
  hero: '#191B27', proBg: '#3A2B21', badgeBg: '#3B2029', pdfStage: '#343A45',
  overlay: 'rgba(3,5,9,0.76)'
};
// Static palette reference for tool metadata; App uses a live palette per selected theme.
const C = LIGHT_THEME;
const THEME_KEY = 'sg-pdf-editor-theme-v1';
const HISTORY_KEY = 'sg-pdf-editor-history-v2';
const ROOT = FileSystem.documentDirectory + 'SGPDF/';
const SCREEN_W = Dimensions.get('window').width;

const TOOLS = [
  { id: 'edit', name: 'Edit PDF', detail: 'Select and edit existing text directly on the page', icon: 'document-text-outline', color: C.red },
  { id: 'merge', name: 'Merge PDFs', detail: 'Combine multiple PDF files into one', icon: 'git-merge-outline', color: C.orange },
  { id: 'split', name: 'Split PDF', detail: 'Extract the page range you need', icon: 'cut-outline', color: C.red }
];

function prettySize(bytes) {
  if (!bytes) return 'PDF document';
  if (bytes < 1024 * 1024) return Math.max(1, Math.round(bytes / 1024)) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}
function cleanTitle(name) {
  return (name || 'Document.pdf').replace(/\.pdf$/i, '');
}

function friendlyPdfError(error) {
  const raw = String(error?.message || 'The PDF operation could not be completed.');
  const causeMarker = raw.lastIndexOf('Caused by:');
  let message = causeMarker >= 0 ? raw.slice(causeMarker + 'Caused by:'.length).trim() : raw;
  message = message.replace(/^(?:java\.[\w.]+|kotlin\.[\w.]+|Error):\s*/i, '').trim();

  if (/cannot be safely edited as one text run|split across multiple|more than one PDF text operation/i.test(message)) {
    return 'This text is split across multiple parts inside the PDF. The editor cannot safely replace it yet, so your original document has been left unchanged.';
  }
  if (/cannot encode one or more replacement characters/i.test(message)) {
    return 'The original PDF font does not support one or more characters in the new text. Try characters supported by that font.';
  }
  if (/password|encrypt/i.test(message)) {
    return 'This PDF is password-protected or encrypted. Open an unlocked copy to continue.';
  }
  return message.replace(/^Call to function '[^']+' has been rejected\.\s*/i, '') || 'The PDF operation could not be completed.';
}
function ActionButton({ title, icon, onPress, secondary = false, styles, C }) {
  return (
    <Pressable onPress={onPress} style={[styles.actionButton, secondary && styles.secondaryButton]}>
      {icon ? <Ionicons name={icon} size={18} color={secondary ? C.text : '#FFFFFF'} /> : null}
      <Text style={[styles.actionButtonText, secondary && { color: C.text }]}>{title}</Text>
    </Pressable>
  );
}
function SmallTool({ item, onPress, styles }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [styles.toolCard, pressed && { opacity: 0.7 }]}>
      <View style={[styles.toolIcon, { backgroundColor: item.color + '20' }]}>
        <Ionicons name={item.icon} size={21} color={item.color} />
      </View>
      <Text style={styles.toolName}>{item.name}</Text>
      <Text style={styles.toolDetail}>{item.detail}</Text>
    </Pressable>
  );
}

export default function App() {
  const [screen, setScreen] = useState('home');
  const [currentDoc, setCurrentDoc] = useState(null);
  const [recent, setRecent] = useState([]);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const [busyText, setBusyText] = useState('Working on your PDF…');
  const [pageNo, setPageNo] = useState(1);
  const [pageCount, setPageCount] = useState(0);
  const [pdfError, setPdfError] = useState('');
  const [textEditMode, setTextEditMode] = useState(false);
  const [textPageData, setTextPageData] = useState(null);
  const [selectedTextBlock, setSelectedTextBlock] = useState(null);
  const [inlineEditorLayout, setInlineEditorLayout] = useState(null);
  const [pdfCanvasSize, setPdfCanvasSize] = useState({ width: SCREEN_W - 24, height: 420 });
  const [activeTool, setActiveTool] = useState(null);
  const [values, setValues] = useState({});
  const [photoUri, setPhotoUri] = useState(null);
  const [formFields, setFormFields] = useState([]);
  const [query, setQuery] = useState('');
  const [theme, setTheme] = useState('light');
  const [themeReady, setThemeReady] = useState(false);
  const C = theme === 'light' ? LIGHT_THEME : DARK_THEME;
  const styles = useMemo(() => createStyles(C), [theme]);

  const updateValue = (key, value) => setValues(old => ({ ...old, [key]: value }));

  const persistRecent = useCallback(async (items) => {
    try { await Storage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, 60))); } catch (e) {}
  }, []);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const savedTheme = await Storage.getItem(THEME_KEY);
        if (alive && (savedTheme === 'light' || savedTheme === 'dark')) setTheme(savedTheme);
      } catch (e) {}
      if (alive) setThemeReady(true);
    })();
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    if (themeReady) Storage.setItem(THEME_KEY, theme).catch(() => {});
  }, [theme, themeReady]);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const raw = await Storage.getItem(HISTORY_KEY);
        const rows = raw ? JSON.parse(raw) : [];
        const valid = [];
        for (const item of rows) {
          if (!item?.uri) continue;
          const info = await FileSystem.getInfoAsync(item.uri);
          if (info.exists) valid.push(item);
        }
        if (alive) setRecent(valid.slice(0, 60));
      } catch (e) {}
    })();
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    const sub = BackHandler.addEventListener('hardwareBackPress', () => {
      if (activeTool) { setActiveTool(null); return true; }
      if (screen === 'viewer') { setScreen('home'); return true; }
      if (screen !== 'home') { setScreen('home'); return true; }
      return false;
    });
    return () => sub.remove();
  }, [activeTool, screen]);

  const addToRecent = useCallback(async (doc) => {
    setRecent(old => {
      const next = [doc, ...old.filter(item => item.uri !== doc.uri)].slice(0, 60);
      persistRecent(next);
      return next;
    });
  }, [persistRecent]);

  const ensureRoot = async () => {
    const info = await FileSystem.getInfoAsync(ROOT);
    if (!info.exists) await FileSystem.makeDirectoryAsync(ROOT, { intermediates: true });
  };

  const importAsset = async (asset) => {
    await ensureRoot();
    const original = asset.name || asset.fileName || 'Document.pdf';
    const safe = original.replace(/[^a-z0-9._-]/gi, '_').replace(/\.pdf$/i, '');
    const dest = ROOT + safe + '_' + Date.now() + '.pdf';
    await FileSystem.copyAsync({ from: asset.uri, to: dest });
    const info = await FileSystem.getInfoAsync(dest);
    const doc = {
      id: String(Date.now()), uri: dest, title: cleanTitle(original),
      size: info.size || asset.size || 0, updatedAt: new Date().toISOString()
    };
    await addToRecent(doc);
    return doc;
  };

  const openAsset = async (asset) => {
    const doc = await importAsset(asset);
    setCurrentDoc(doc);
    setPageNo(1);
    setPageCount(0);
    setPdfError('');
    setScreen('viewer');
  };

  const pickPdf = async (multiple = false) => {
    const result = await DocumentPicker.getDocumentAsync({
      type: 'application/pdf', multiple, copyToCacheDirectory: true
    });
    return result.canceled ? [] : (result.assets || []);
  };

  const chooseAndOpen = async () => {
    try {
      const files = await pickPdf(false);
      if (files.length) await openAsset(files[0]);
    } catch (e) { Alert.alert('Could not open PDF', e.message || 'Try another PDF.'); }
  };

  const saveAndOpen = async (uri, title, requestedPage = 1) => {
    const info = await FileSystem.getInfoAsync(uri);
    if (!info.exists || info.isDirectory || !info.size) {
      throw new Error('The PDF output was not saved correctly. Your source document remains available.');
    }
    const doc = {
      id: String(Date.now()), uri, title: cleanTitle(title),
      size: info.size || 0, updatedAt: new Date().toISOString()
    };
    await addToRecent(doc);
    setCurrentDoc(doc);
    setPageNo(Math.max(1, Math.floor(Number(requestedPage) || 1)));
    setPageCount(0);
    setPdfError('');
    setScreen('viewer');
  };

  const withBusy = async (label, work) => {
    // State updates are asynchronous; a ref prevents two rapid taps from
    // starting overlapping writes against the same PDF.
    if (busyRef.current) return;
    busyRef.current = true;
    try {
      setBusy(true);
      setBusyText(label || 'Working on your PDF…');
      await work();
    } catch (e) {
      Alert.alert('PDF operation failed', friendlyPdfError(e));
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  };

  const openTool = async (id) => {
    if (id === 'open') { await chooseAndOpen(); return; }
    if (id === 'edit') {
      if (currentDoc?.uri) setScreen('viewer');
      else await chooseAndOpen();
      return;
    }
    if (id === 'merge') {
      await withBusy('Merging PDF files…', async () => {
        const files = await pickPdf(true);
        if (files.length < 2) {
          if (files.length === 1) Alert.alert('Select at least two PDF files to merge.');
          return;
        }
        const output = await mergePdfs(files.map(file => file.uri));
        await saveAndOpen(output, 'Merged PDF');
      });
      return;
    }
    if (id === 'images') {
      await withBusy('Creating your PDF…', async () => {
        const result = await ImagePicker.launchImageLibraryAsync({
          mediaTypes: ['images'], allowsMultipleSelection: true, quality: 0.94
        });
        if (result.canceled || !result.assets?.length) return;
        const output = await imagesToPdf(result.assets.map(asset => asset.uri));
        await saveAndOpen(output, 'Images to PDF');
      });
      return;
    }
    if (id === 'edit' && currentDoc) { setScreen('viewer'); return; }

    let doc = currentDoc;
    if (!doc) {
      const files = await pickPdf(false);
      if (!files.length) return;
      doc = await importAsset(files[0]);
      setCurrentDoc(doc);
      setScreen('viewer');
      setPageNo(1);
    }
    if (id === 'image') {
      const image = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.95 });
      if (image.canceled || !image.assets?.[0]) return;
      setPhotoUri(image.assets[0].uri);
    } else {
      setPhotoUri(null);
    }
    if (id === 'forms') {
      try { setFormFields(await listFormFields(doc.uri)); } catch (e) { setFormFields([]); }
    }
    const defaults = {
      page: String(pageNo || 1), text: '', x: '10', y: '20', width: '45', height: '10',
      fontSize: '18', start: '1', end: '1', angle: '90', order: '',
      fieldName: '', fieldValue: '', watermark: 'CONFIDENTIAL', margin: '28',
      fontFamily: 'Helvetica', bold: false, italic: false, color: '#202633',
      searchText: '', replacementText: ''
    };
    setValues(defaults);
    setActiveTool(id);
  };

  const applyTool = async () => {
    if (!currentDoc?.uri) return;
    const tool = activeTool;
    const returnPage = tool === 'existingText'
      ? Math.max(1, Number(selectedTextBlock?.pageNumber || pageNo))
      : 1;
    await withBusy('Applying changes…', async () => {
      const p = Math.max(1, parseInt(values.page || pageNo || '1', 10) || 1);
      const rect = {
        page: p - 1, x: Number(values.x), y: Number(values.y),
        width: Number(values.width), height: Number(values.height)
      };
      let output;
      let name = 'Edited PDF';
      switch (tool) {
        case 'text':
          output = await drawTextOverlay(currentDoc.uri, { ...rect, text: values.text, fontSize: Number(values.fontSize) || 18, fontFamily: values.fontFamily, bold: values.bold, italic: values.italic, color: values.color });
          name = 'Text added PDF'; break;
        case 'existingText':
          if (!selectedTextBlock) throw new Error('Tap an existing text block on the PDF first.');
          output = await replacePdfTextBlock(currentDoc.uri, selectedTextBlock, { text: values.text });
          name = String(values.text || '').trim() ? 'Existing Text Edited' : 'Text Removed';
          break;
        case 'findReplace':
          output = await replaceAllPdfText(currentDoc.uri, values.searchText, values.replacementText, {
            fontSize: Number(values.fontSize), fontFamily: values.fontFamily, bold: values.bold, italic: values.italic, color: values.color
          });
          name = 'Find and Replace'; break;
        case 'cover':
          output = await coverAndReplace(currentDoc.uri, { ...rect, text: values.text, fontSize: Number(values.fontSize) || 16 });
          name = 'Covered and replaced PDF'; break;
        case 'highlight':
          output = await drawHighlight(currentDoc.uri, rect);
          name = 'Highlighted PDF'; break;
        case 'sign':
          output = await drawTextOverlay(currentDoc.uri, { ...rect, text: values.text, fontSize: Number(values.fontSize) || 22, signature: true });
          name = 'Signed PDF'; break;
        case 'image':
          if (!photoUri) throw new Error('Choose an image first.');
          output = await addImageOverlay(currentDoc.uri, photoUri, p - 1);
          name = 'Image added PDF'; break;
        case 'watermark':
          output = await addWatermark(currentDoc.uri, values.watermark || 'CONFIDENTIAL');
          name = 'Watermarked PDF'; break;
        case 'numbers':
          output = await addPageNumbers(currentDoc.uri, Number(values.margin) || 28);
          name = 'Numbered PDF'; break;
        case 'split': {
          const startText = String(values.start ?? '').trim();
          const endText = String(values.end ?? '').trim();
          if (!/^\d+$/.test(startText) || !/^\d+$/.test(endText)) {
            throw new Error('Enter whole page numbers for both the start and end of the split range.');
          }
          const start = Number(startText);
          const end = Number(endText);
          if (start < 1 || end < start || end > pageCount) {
            throw new Error('Enter a valid split range between page 1 and page ' + pageCount + '.');
          }
          const outputs = await splitPdf(currentDoc.uri, [{ start, end }]);
          output = outputs[0]; name = 'Pages ' + start + '-' + end; break;
        }
        case 'rotate': {
          const page = parseInt(values.page, 10);
          output = await rotatePdf(currentDoc.uri, Number(values.angle) || 90, page > 0 ? [page - 1] : undefined);
          name = 'Rotated PDF'; break;
        }
        case 'delete':
          output = await deletePage(currentDoc.uri, p - 1);
          name = 'Page removed PDF'; break;
        case 'reorder': {
          const order = (values.order || '').split(',').map(v => parseInt(v.trim(), 10)).filter(v => Number.isFinite(v));
          output = await reorderPages(currentDoc.uri, order);
          name = 'Reordered PDF'; break;
        }
        case 'blank':
          output = await insertBlankPage(currentDoc.uri, p - 1);
          name = 'Blank page inserted'; break;
        case 'forms':
          output = await fillFormField(currentDoc.uri, values.fieldName, values.fieldValue || '');
          name = 'Filled PDF form'; break;
        default:
          throw new Error('This editing action is not available yet.');
      }
      // Keep the editor state intact until the output is verified and reopened.
      await saveAndOpen(output, name, returnPage);
      setActiveTool(null);
      if (tool === 'existingText') {
        setTextEditMode(false);
        setSelectedTextBlock(null);
        setInlineEditorLayout(null);
        setTextPageData(null);
      }
    });
  };

  const exportCurrent = async () => {
    if (!currentDoc?.uri) return;
    await withBusy('Preparing export…', async () => {
      if (Platform.OS === 'android' && FileSystem.StorageAccessFramework) {
        const permission = await FileSystem.StorageAccessFramework.requestDirectoryPermissionsAsync();
        if (!permission.granted) return;
        const target = await FileSystem.StorageAccessFramework.createFileAsync(
          permission.directoryUri, (currentDoc.title || 'Document') + '.pdf', 'application/pdf'
        );
        const data = await FileSystem.readAsStringAsync(currentDoc.uri, { encoding: FileSystem.EncodingType.Base64 });
        await FileSystem.writeAsStringAsync(target, data, { encoding: FileSystem.EncodingType.Base64 });
        Alert.alert('Saved successfully', 'Your PDF was saved to the selected folder.');
      } else {
        await Sharing.shareAsync(currentDoc.uri, { mimeType: 'application/pdf' });
      }
    });
  };

  const shareCurrent = async () => {
    if (!currentDoc?.uri) return;
    if (await Sharing.isAvailableAsync()) await Sharing.shareAsync(currentDoc.uri, { mimeType: 'application/pdf' });
    else Alert.alert('Sharing unavailable', 'Your device does not support sharing.');
  };

  const enterExistingTextEdit = async () => {
    if (!currentDoc?.uri || busyRef.current) return;
    busyRef.current = true;
    try {
      setBusy(true); setBusyText('Detecting text on this page…');
      const data = await extractPdfTextPage(currentDoc.uri, pageNo);
      if (Number(data.pageRotation || 0) % 360 !== 0) {
        Alert.alert(
          'Rotate this page first',
          'The custom text editor currently needs a page in its normal orientation so text selection remains accurate.'
        );
        return;
      }
      setTextPageData(data); setTextEditMode(true);
      Alert.alert('Text selection is on', data.blocks?.length
        ? 'Tap directly on an existing text line to edit it. Scanned/image-only pages have no selectable text.'
        : 'No selectable text was found on this page. It may be a scanned image or contain outlined text.');
    } catch (error) {
      Alert.alert('Text detection failed', friendlyPdfError(error));
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  };

  const handlePdfTap = async (page, x, y) => {
    if (!textEditMode || !currentDoc?.uri || busyRef.current) return;
    busyRef.current = true;
    try {
      const data = textPageData?.pageNumber === page ? textPageData : await extractPdfTextPage(currentDoc.uri, page);
      if (data !== textPageData) setTextPageData(data);
      // Android react-native-pdf forwards MotionEvent.getX()/getY() from
      // the full PdfView, not from the centered PDF page. Convert the view-local
      // pixel coordinates into page points using the same FIT_BOTH geometry.
      // Text-edit mode locks zoom to 1 so this mapping remains deterministic.
      const density = PixelRatio.get();
      const canvasWidthPx = Math.max(1, pdfCanvasSize.width * density);
      const canvasHeightPx = Math.max(1, pdfCanvasSize.height * density);
      const pageAspect = data.pageWidth / data.pageHeight;
      const displayWidthPx = Math.min(canvasWidthPx, canvasHeightPx * pageAspect);
      const displayHeightPx = displayWidthPx / pageAspect;
      const pageLeftPx = (canvasWidthPx - displayWidthPx) / 2;
      const pageTopPx = (canvasHeightPx - displayHeightPx) / 2;
      const scale = displayWidthPx / data.pageWidth;
      const tapX = (Number(x) - pageLeftPx) / scale;
      const tapY = (Number(y) - pageTopPx) / scale;
      const blocks = data.blocks || [];
      const hit = blocks.find(item => tapX >= item.x - 5 && tapX <= item.x + item.width + 5 && tapY >= item.y - 8 && tapY <= item.y + item.height + 8)
        || blocks.map(item => ({ item, distance: Math.hypot((item.x + item.width / 2) - tapX, (item.y + item.height / 2) - tapY) }))
          .filter(entry => entry.distance < Math.max(24, Math.min(60, (entry.item.height || 12) * 3)))
          .sort((a, b) => a.distance - b.distance)[0]?.item;
      if (!hit) { Alert.alert('No text at this point', 'Tap directly on a visible text line.'); return; }
      const matchingBlocks = blocks.filter(item => String(item.text || '').trim() === String(hit.text || '').trim());
      const occurrenceIndex = Math.max(0, matchingBlocks.findIndex(item => item === hit || (
        item.x === hit.x && item.y === hit.y && item.width === hit.width && item.height === hit.height
      )));
      setSelectedTextBlock({ ...hit, occurrenceIndex, pageNumber: page, pageWidth: data.pageWidth, pageHeight: data.pageHeight });
      const pageScale = Math.min(pdfCanvasSize.width / data.pageWidth, pdfCanvasSize.height / data.pageHeight);
      const pageW = data.pageWidth * pageScale;
      const pageH = data.pageHeight * pageScale;
      setInlineEditorLayout({ left: (pdfCanvasSize.width - pageW) / 2 + hit.x * pageScale, top: (pdfCanvasSize.height - pageH) / 2 + hit.y * pageScale, width: Math.max(48, hit.width * pageScale), height: Math.max(28, Math.max(hit.height, hit.fontSize || 12) * pageScale), fontSize: Math.max(8, (hit.fontSize || 12) * pageScale) });
      setValues(old => ({ ...old, page: String(page), text: hit.text,
        x: String(hit.x / data.pageWidth * 100), y: String(hit.y / data.pageHeight * 100),
        width: String(hit.width / data.pageWidth * 100), height: String(Math.max(hit.height, hit.fontSize || 12) / data.pageHeight * 100),
        fontSize: String(Math.max(5, Number(hit.fontSize) || 12)),
        fontFamily: hit.fontFamily || (/times/i.test(hit.fontName || '') ? 'TimesRoman' : /courier/i.test(hit.fontName || '') ? 'Courier' : 'Helvetica'),
        bold: !!hit.bold, italic: !!hit.italic, color: hit.color || '#202633'
      }));
      setActiveTool('existingText');
    } catch (error) {
      Alert.alert('Could not select text', friendlyPdfError(error));
    } finally {
      busyRef.current = false;
    }
  };

  const toggleTheme = () => setTheme(current => current === 'light' ? 'dark' : 'light');

  const openRecent = async (doc) => {
    const info = await FileSystem.getInfoAsync(doc.uri);
    if (!info.exists) {
      Alert.alert('File not found', 'This PDF is no longer stored on this device.');
      return;
    }
    setCurrentDoc(doc);
    setPageNo(1);
    setPageCount(0);
    setPdfError('');
    setScreen('viewer');
    await addToRecent({ ...doc, updatedAt: new Date().toISOString() });
  };

  const removeRecent = (doc) => {
    Alert.alert('Remove from recent?', 'This removes the history entry. The saved PDF file is not deleted.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Remove', style: 'destructive', onPress: () => {
        setRecent(old => {
          const next = old.filter(item => item.uri !== doc.uri);
          persistRecent(next);
          return next;
        });
      }}
    ]);
  };

  const filteredTools = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? TOOLS.filter(t => (t.name + ' ' + t.detail).toLowerCase().includes(q)) : TOOLS;
  }, [query]);

  const renderToolFields = () => {
    const input = (key, label, placeholder, keyboardType = 'default') => (
      <View style={styles.formField} key={key}>
        <Text style={styles.formLabel}>{label}</Text>
        <TextInput
          value={String(values[key] ?? '')}
          onChangeText={v => updateValue(key, v)}
          placeholder={placeholder}
          placeholderTextColor={C.faint}
          keyboardType={keyboardType}
          style={styles.formInput}
          autoCapitalize={['text','watermark','fieldValue'].includes(key) ? 'sentences' : 'none'}
          multiline={key === 'text' || key === 'fieldValue'}
        />
      </View>
    );
    const coordinateFields = (
      <View style={styles.twoColumns}>
        {input('page', 'Page number', '1', 'number-pad')}
        {input('fontSize', 'Text size', '18', 'number-pad')}
      </View>
    );
    const formattingFields = <>
      <View style={styles.twoColumns}>
        {['Helvetica','TimesRoman','Courier'].map(family => <Pressable key={family} onPress={() => updateValue('fontFamily', family)} style={{ flex: 1, padding: 9, borderRadius: 9, borderWidth: 1, borderColor: values.fontFamily === family ? C.red : C.line, backgroundColor: C.card }}><Text style={{ color: C.text, fontSize: 10, textAlign: 'center', fontWeight: '700' }}>{family === 'TimesRoman' ? 'Times' : family}</Text></Pressable>)}
      </View>
      <View style={styles.twoColumns}>
        <Pressable onPress={() => updateValue('bold', !values.bold)} style={{ flex: 1, padding: 10, borderRadius: 9, backgroundColor: values.bold ? C.proBg : C.card, borderWidth: 1, borderColor: values.bold ? C.red : C.line }}><Text style={{ color: C.text, textAlign: 'center', fontWeight: '900' }}>B Bold</Text></Pressable>
        <Pressable onPress={() => updateValue('italic', !values.italic)} style={{ flex: 1, padding: 10, borderRadius: 9, backgroundColor: values.italic ? C.proBg : C.card, borderWidth: 1, borderColor: values.italic ? C.red : C.line }}><Text style={{ color: C.text, textAlign: 'center', fontStyle: 'italic' }}>I Italic</Text></Pressable>
      </View>
      <View style={{ flexDirection: 'row', gap: 10, alignItems: 'center', marginBottom: 10 }}>
        <Text style={{ color: C.muted, fontSize: 10, fontWeight: '800' }}>Colour</Text>
        {['#202633','#D62828','#1565C0','#16834A','#7B2CBF','#111111'].map(color => <Pressable key={color} onPress={() => updateValue('color', color)} style={{ width: 24, height: 24, borderRadius: 12, backgroundColor: color, borderWidth: values.color === color ? 3 : 1, borderColor: values.color === color ? C.orange : C.line }} />)}
      </View>
    </>;
    if (activeTool === 'text') return <>
      {input('text', 'Text to add', 'Enter your text')}
      {coordinateFields}
      <View style={styles.twoColumns}>{input('x', 'Left position (%)', '10', 'numeric')}{input('y', 'Top position (%)', '20', 'numeric')}</View>
      {formattingFields}
    </>;
    if (activeTool === 'existingText') return <>
      <Text style={styles.modalHint}>Selected text: “{selectedTextBlock?.text || ''}”. Edit the text, style, or position. Leave the replacement empty to remove the visible text. This is a visual replacement layer, not secure redaction.</Text>
      {input('text', 'Replacement text', 'Enter replacement text')}
      <View style={styles.twoColumns}>{input('fontSize', 'Font size', '12', 'numeric')}{input('x', 'Left position (%)', '10', 'numeric')}</View>
      <View style={styles.twoColumns}>{input('y', 'Top position (%)', '20', 'numeric')}{input('width', 'Text box width (%)', '45', 'numeric')}</View>
      {input('height', 'Text box height (%)', '5', 'numeric')}
      {formattingFields}
    </>;
    if (activeTool === 'findReplace') return <>
      <Text style={styles.modalHint}>Find and replace matching text across all pages. Scanned pages and text converted to outlines are not searchable.</Text>
      {input('searchText', 'Find text', 'Text to find')}
      {input('replacementText', 'Replace with', 'New text')}
      {input('fontSize', 'Replacement font size', '12', 'numeric')}
      {formattingFields}
    </>;
    if (activeTool === 'cover') return <>
      <Text style={styles.modalHint}>Covers a selected rectangle with white and draws replacement text over it. This is a visual overlay, not secure redaction.</Text>
      {input('text', 'Replacement text', 'Type replacement text')}
      {coordinateFields}
      <View style={styles.twoColumns}>{input('x', 'Left (%)', '10', 'numeric')}{input('y', 'Top (%)', '20', 'numeric')}</View>
      <View style={styles.twoColumns}>{input('width', 'Box width (%)', '45', 'numeric')}{input('height', 'Box height (%)', '10', 'numeric')}</View>
    </>;
    if (activeTool === 'highlight') return <>
      {input('page', 'Page number', String(pageNo), 'number-pad')}
      <View style={styles.twoColumns}>{input('x', 'Left (%)', '10', 'numeric')}{input('y', 'Top (%)', '20', 'numeric')}</View>
      <View style={styles.twoColumns}>{input('width', 'Width (%)', '45', 'numeric')}{input('height', 'Height (%)', '10', 'numeric')}</View>
      <Text style={styles.modalHint}>Position and size are percentages of the selected page.</Text>
    </>;
    if (activeTool === 'sign') return <>
      {input('text', 'Signature text', 'Type your full name')}
      {coordinateFields}
      <View style={styles.twoColumns}>{input('x', 'Left position (%)', '10', 'numeric')}{input('y', 'Top position (%)', '75', 'numeric')}</View>
      <Text style={styles.modalHint}>This places a typed italic signature. A hand-drawn signature pad is not included yet.</Text>
    </>;
    if (activeTool === 'image') return <>
      <Text style={styles.modalHint}>{photoUri ? 'Image selected. It will be placed near the centre of the chosen page.' : 'No image selected.'}</Text>
      {input('page', 'Page number', String(pageNo), 'number-pad')}
    </>;
    if (activeTool === 'watermark') return <>{input('watermark', 'Watermark text', 'CONFIDENTIAL')}</>;
    if (activeTool === 'numbers') return <>{input('margin', 'Bottom margin (points)', '28', 'numeric')}</>;
    if (activeTool === 'split') return <View style={styles.twoColumns}>{input('start', 'First page', '1', 'number-pad')}{input('end', 'Last page', '1', 'number-pad')}</View>;
    if (activeTool === 'rotate') return <>
      {input('angle', 'Rotation (90, 180 or 270)', '90', 'number-pad')}
      {input('page', 'Specific page (0 = all pages)', '0', 'number-pad')}
    </>;
    if (activeTool === 'delete' || activeTool === 'blank') return <>{input('page', activeTool === 'delete' ? 'Page to delete' : 'Insert after page', String(pageNo), 'number-pad')}</>;
    if (activeTool === 'reorder') return <>
      {input('order', 'New page order', '3,1,2')}
      <Text style={styles.modalHint}>Enter every page number once in the new sequence. Example: 3,1,2.</Text>
    </>;
    if (activeTool === 'forms') return <>
      <Text style={styles.modalHint}>Supported fields found: {formFields.length ? formFields.map(f => f.name).join(', ') : 'No supported form fields detected.'}</Text>
      {input('fieldName', 'Exact field name', 'Field name')}
      {input('fieldValue', 'Value', 'Enter field value')}
    </>;
    return null;
  };

  const renderHome = () => (
    <ScrollView contentContainerStyle={styles.homeContent} keyboardShouldPersistTaps="handled">
      <View style={styles.hero}>
        <View style={styles.heroTop}>
          <Image source={require('./assets/sg-pdf-editor-icon.png')} style={styles.logo} />
          <View style={{ flex: 1 }}>
            <Text style={styles.brand}>SG PDF Editor</Text>
            <Text style={styles.brandSub}>READ · EDIT · ORGANIZE · EXPORT</Text>
          </View>
          <View style={styles.proPill}><Ionicons name="sparkles" size={13} color={C.orange} /><Text style={styles.proPillText}>PRO</Text></View>
        </View>
        <Text style={styles.heroTitle}>Your PDFs.{"\n"}Fully in control.</Text>
        <Text style={styles.heroBody}>A clean workspace for reading, editing, arranging and sharing your documents.</Text>
        <ActionButton styles={styles} C={C} title="Open a PDF" icon="folder-open-outline" onPress={chooseAndOpen} />
        <Pressable onPress={() => openTool('images')} style={styles.heroSecondary}>
          <Ionicons name="images-outline" size={18} color={C.text} />
          <Text style={styles.heroSecondaryText}>Create PDF from photos</Text>
          <Ionicons name="arrow-forward" size={17} color={C.muted} />
        </Pressable>
      </View>

      <View style={styles.sectionHeader}>
        <View><Text style={styles.sectionTitle}>PDF workspace</Text><Text style={styles.sectionSub}>Tools available in this build</Text></View>
        <Text style={styles.countLabel}>{TOOLS.length} TOOLS</Text>
      </View>
      <View style={styles.searchBox}>
        <Ionicons name="search" size={18} color={C.muted} />
        <TextInput value={query} onChangeText={setQuery} placeholder="Find a PDF tool…" placeholderTextColor={C.faint} style={styles.searchInput} />
        {query ? <Pressable onPress={() => setQuery('')}><Ionicons name="close-circle" size={18} color={C.muted} /></Pressable> : null}
      </View>
      <View style={styles.toolsGrid}>
        {filteredTools.map(item => <SmallTool styles={styles} key={item.id} item={item} onPress={() => openTool(item.id)} />)}
      </View>
      <View style={styles.sectionHeader}>
        <View><Text style={styles.sectionTitle}>Recent documents</Text><Text style={styles.sectionSub}>Your history stays on this device</Text></View>
        <Pressable onPress={() => setScreen('recent')}><Text style={styles.viewAll}>View all</Text></Pressable>
      </View>
      {recent.slice(0, 3).length ? recent.slice(0, 3).map(doc => (
        <Pressable key={doc.uri} onPress={() => openRecent(doc)} style={styles.recentCard}>
          <View style={styles.pdfBadge}><Ionicons name="document-text" size={21} color={C.red} /></View>
          <View style={{ flex: 1 }}>
            <Text numberOfLines={1} style={styles.recentTitle}>{doc.title}</Text>
            <Text style={styles.recentMeta}>{prettySize(doc.size)} · {new Date(doc.updatedAt).toLocaleDateString()}</Text>
          </View>
          <Ionicons name="chevron-forward" size={18} color={C.faint} />
        </Pressable>
      )) : <View style={styles.emptyCard}><Ionicons name="time-outline" size={25} color={C.faint} /><Text style={styles.emptyTitle}>No recent PDFs</Text><Text style={styles.emptyText}>Open or create a document and it will appear here.</Text></View>}
      <Text style={styles.privacy}>Your files are saved inside this app. Share or export only when you choose.</Text>
    </ScrollView>
  );

  const renderRecent = () => (
    <ScrollView contentContainerStyle={styles.homeContent}>
      <Text style={styles.sectionTitle}>Recent documents</Text>
      <Text style={styles.sectionSub}>Your saved history across app restarts</Text>
      {recent.length ? recent.map(doc => (
        <View key={doc.uri} style={styles.recentCard}>
          <Pressable onPress={() => openRecent(doc)} style={styles.recentOpen}>
            <View style={styles.pdfBadge}><Ionicons name="document-text" size={21} color={C.red} /></View>
            <View style={{ flex: 1 }}>
              <Text numberOfLines={1} style={styles.recentTitle}>{doc.title}</Text>
              <Text style={styles.recentMeta}>{prettySize(doc.size)} · {new Date(doc.updatedAt).toLocaleString()}</Text>
            </View>
          </Pressable>
          <Pressable onPress={() => removeRecent(doc)} hitSlop={12} style={styles.moreButton}><Ionicons name="ellipsis-vertical" size={19} color={C.muted} /></Pressable>
        </View>
      )) : <View style={styles.emptyCard}><Ionicons name="folder-open-outline" size={28} color={C.faint} /><Text style={styles.emptyTitle}>Nothing here yet</Text><Text style={styles.emptyText}>Your opened and edited PDFs will be collected here.</Text></View>}
    </ScrollView>
  );

  const renderViewer = () => (
    <View style={styles.viewerScreen}>
      <View style={styles.viewerHeader}>
        <Pressable style={styles.headerIcon} onPress={() => setScreen('home')}><Ionicons name="arrow-back" size={22} color={C.text} /></Pressable>
        <View style={{ flex: 1 }}>
          <Text numberOfLines={1} style={styles.viewerTitle}>{currentDoc?.title || 'PDF document'}</Text>
          <Text style={styles.viewerSub}>{pageCount ? 'Page ' + pageNo + ' of ' + pageCount : 'PDF viewer'}</Text>
        </View>
        <Pressable style={styles.headerIcon} onPress={toggleTheme} accessibilityLabel="Toggle light and dark theme"><Ionicons name={theme === 'light' ? 'moon-outline' : 'sunny-outline'} size={20} color={C.text} /></Pressable>
        <Pressable style={styles.headerIcon} onPress={shareCurrent}><Ionicons name="share-social-outline" size={21} color={C.text} /></Pressable>
        <Pressable style={styles.headerIcon} onPress={exportCurrent}><Ionicons name="download-outline" size={22} color={C.text} /></Pressable>
      </View>
      <View style={styles.pdfCanvas} onLayout={event => setPdfCanvasSize(event.nativeEvent.layout)}>
        {currentDoc ? (
          <Pdf
            // Recreate the native PDF view when entering/leaving edit mode.
            // This resets any previous pinch zoom while preserving the current page.
            key={currentDoc.uri + ':' + (textEditMode ? 'edit' : 'view')}
            page={pageNo}
            source={{ uri: currentDoc.uri, cache: false }}
            style={styles.pdf}
            trustAllCerts={false}
            enableAntialiasing
            enableAnnotationRendering
            fitPolicy={textEditMode ? 2 : 0}
            enablePaging={textEditMode}
            // Text hit-testing uses the unzoomed FIT_BOTH page geometry below.
            // Keep the viewer at 1x while selecting/editing so tap coordinates and
            // the inline editor cannot drift after a double-tap or pinch gesture.
            enableDoubleTapZoom={!textEditMode}
            minScale={1}
            maxScale={textEditMode ? 1 : 5}
            spacing={10}
            onLoadComplete={(numberOfPages) => { setPageCount(numberOfPages); setPdfError(''); }}
            onPageSingleTap={(page, x, y) => handlePdfTap(page, x, y)}
            onPageChanged={(page) => setPageNo(page)}
            onError={(error) => setPdfError(error?.message || 'This PDF could not be rendered.')}
            onPressLink={(url) => Alert.alert('PDF link', url)}
          />
        ) : null}
        {textEditMode && selectedTextBlock && inlineEditorLayout ? (
          <View style={[styles.inlineTextEditor, { left: inlineEditorLayout.left, top: inlineEditorLayout.top, width: Math.max(inlineEditorLayout.width, 90), minHeight: inlineEditorLayout.height }]}>
            <TextInput value={String(values.text ?? '')} onChangeText={value => updateValue('text', value)} autoFocus selectTextOnFocus multiline={false} returnKeyType="done" onSubmitEditing={applyTool}
              style={[styles.inlineTextInput, { fontSize: Math.min(30, Math.max(8, inlineEditorLayout.fontSize)), fontWeight: values.bold ? '700' : '400', fontStyle: values.italic ? 'italic' : 'normal', color: values.color || '#202633' }]} />
            <View style={styles.inlineEditorActions}>
              <Pressable onPress={() => { setSelectedTextBlock(null); setInlineEditorLayout(null); }} style={styles.inlineCancel}><Text style={styles.inlineActionText}>Cancel</Text></Pressable>
              <Pressable onPress={applyTool} style={styles.inlineApply}><Ionicons name="checkmark" size={16} color="#FFFFFF" /><Text style={styles.inlineApplyText}>Apply</Text></Pressable>
            </View>
          </View>
        ) : null}
        {pdfError ? <View style={styles.viewerError}><Ionicons name="alert-circle-outline" size={28} color={C.red} /><Text style={styles.viewerErrorTitle}>Unable to render this PDF</Text><Text style={styles.viewerErrorText}>{pdfError}</Text><Text style={styles.viewerErrorText}>The file may be damaged, encrypted or unsupported.</Text></View> : null}
      </View>
      <View style={styles.editToolbar}>
        <View style={styles.editToolbarTop}>
          <View>
            <Text style={styles.toolbarTitle}>Quick edit</Text>
            <Text style={styles.toolbarHint}>
              Tap an existing text line to edit it in place with its original PDF styling.
            </Text>
          </View>
          <Text style={styles.toolbarPage}>{pageCount ? 'PAGE ' + pageNo + ' / ' + pageCount : ''}</Text>
        </View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.toolbarScroll}>
          <Pressable
            onPress={() => textEditMode ? (setTextEditMode(false), setTextPageData(null), setSelectedTextBlock(null)) : enterExistingTextEdit()}
            style={[styles.toolbarItem, textEditMode && { backgroundColor: C.proBg }]}
            accessibilityLabel="Edit existing PDF text"
          >
            <Ionicons name="text-outline" size={20} color={C.faint} />
            <Text style={styles.toolbarItemText}>{textEditMode ? 'Done editing' : 'Edit text'}</Text>
          </Pressable>

        </ScrollView>
        <View style={styles.editorBottom}>
          <ActionButton styles={styles} C={C} title="All tools" icon="grid-outline" secondary onPress={() => setScreen('home')} />
          <ActionButton styles={styles} C={C} title="Save to device" icon="download-outline" onPress={exportCurrent} />
        </View>
      </View>
    </View>
  );

  return (
    <SafeAreaView style={styles.safe}>
      <StatusBar barStyle={theme === 'light' ? 'dark-content' : 'light-content'} backgroundColor={C.bg} />
      {screen === 'viewer' ? renderViewer() : (
        <>
          <View style={styles.topHeader}>
            <View style={styles.topBrand}>
              <Image source={require('./assets/sg-pdf-editor-icon.png')} style={styles.topLogo} />
              <View><Text style={styles.topBrandName}>SG PDF Editor</Text><Text style={styles.topBrandLine}>DOCUMENT WORKSPACE</Text></View>
            </View>
            <Pressable style={styles.headerIcon} onPress={toggleTheme} accessibilityLabel="Toggle light and dark theme"><Ionicons name={theme === 'light' ? 'moon-outline' : 'sunny-outline'} size={21} color={C.muted} /></Pressable>
          </View>
          {screen === 'recent' ? renderRecent() : renderHome()}
          <View style={styles.bottomNav}>
            <Pressable onPress={() => setScreen('home')} style={styles.navItem}><Ionicons name="home" size={20} color={screen === 'home' ? C.red : C.faint} /><Text style={[styles.navText, screen === 'home' && styles.navActive]}>Home</Text></Pressable>
            <Pressable onPress={() => setScreen('recent')} style={styles.navItem}><Ionicons name="time-outline" size={20} color={screen === 'recent' ? C.red : C.faint} /><Text style={[styles.navText, screen === 'recent' && styles.navActive]}>Recent</Text></Pressable>
            <Pressable onPress={chooseAndOpen} style={styles.navItem}><Ionicons name="folder-open-outline" size={20} color={C.faint} /><Text style={styles.navText}>Open PDF</Text></Pressable>
          </View>
        </>
      )}

      <Modal visible={!!activeTool && activeTool !== "existingText"} transparent animationType="slide" onRequestClose={() => setActiveTool(null)}>
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.modalBackdrop}>
          <View style={styles.modalSheet}>
            <View style={styles.modalHandle} />
            <View style={styles.modalHeader}>
              <View style={{ flex: 1 }}>
                <Text style={styles.modalTitle}>{activeTool === 'existingText' ? 'Edit selected text' : activeTool === 'findReplace' ? 'Find and replace' : TOOLS.find(t => t.id === activeTool)?.name || 'Edit PDF'}</Text>
                <Text style={styles.modalSubtitle}>Changes are applied to a new copy.</Text>
              </View>
              <Pressable onPress={() => setActiveTool(null)} style={styles.closeButton}><Ionicons name="close" size={22} color={C.text} /></Pressable>
            </View>
            <ScrollView style={styles.modalScroll} keyboardShouldPersistTaps="handled">
              {renderToolFields()}
            </ScrollView>
            <View style={styles.modalActions}>
              <ActionButton styles={styles} C={C} title="Cancel" secondary onPress={() => setActiveTool(null)} />
              <ActionButton styles={styles} C={C} title="Apply changes" icon="checkmark" onPress={applyTool} />
            </View>
          </View>
        </KeyboardAvoidingView>
      </Modal>

      {busy ? (
        <View style={styles.busyOverlay}>
          <View style={styles.busyCard}><ActivityIndicator size="large" color={C.red} /><Text style={styles.busyTitle}>{busyText}</Text><Text style={styles.busySub}>Please keep the app open while this finishes.</Text></View>
        </View>
      ) : null}
    </SafeAreaView>
  );
}

function createStyles(C) {
  return StyleSheet.create({
  safe: { flex: 1, backgroundColor: C.bg },
  topHeader: { height: 66, paddingHorizontal: 18, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', borderBottomWidth: 1, borderBottomColor: C.line },
  topBrand: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  topLogo: { width: 38, height: 38, borderRadius: 11 },
  topBrandName: { color: C.text, fontSize: 16, fontWeight: '900', letterSpacing: -0.3 },
  topBrandLine: { color: C.faint, fontSize: 8, fontWeight: '800', letterSpacing: 1.25, marginTop: 2 },
  headerIcon: { width: 40, height: 40, borderRadius: 13, backgroundColor: C.card, alignItems: 'center', justifyContent: 'center' },
  homeContent: { paddingHorizontal: 17, paddingTop: 17, paddingBottom: 28 },
  hero: { padding: 18, borderRadius: 23, backgroundColor: C.hero, borderWidth: 1, borderColor: C.line, marginBottom: 25, overflow: 'hidden' },
  heroTop: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 18 },
  logo: { width: 48, height: 48, borderRadius: 14 },
  brand: { color: C.text, fontSize: 17, fontWeight: '900' },
  brandSub: { color: C.muted, fontSize: 8, letterSpacing: 1, fontWeight: '800', marginTop: 4 },
  proPill: { flexDirection: 'row', alignItems: 'center', gap: 4, paddingHorizontal: 10, paddingVertical: 6, borderRadius: 20, backgroundColor: C.proBg },
  proPillText: { color: C.orange, fontWeight: '900', fontSize: 9, letterSpacing: 0.6 },
  heroTitle: { color: C.text, fontSize: 31, lineHeight: 35, fontWeight: '900', letterSpacing: -1.1 },
  heroBody: { color: C.muted, fontSize: 12, lineHeight: 18, marginTop: 9, marginBottom: 17, maxWidth: 275 },
  actionButton: { minHeight: 46, borderRadius: 14, paddingHorizontal: 15, backgroundColor: C.red, alignItems: 'center', justifyContent: 'center', flexDirection: 'row', gap: 8, flex: 1 },
  secondaryButton: { backgroundColor: C.card2, borderWidth: 1, borderColor: C.line },
  actionButtonText: { color: '#FFFFFF', fontWeight: '900', fontSize: 12 },
  heroSecondary: { flexDirection: 'row', alignItems: 'center', gap: 9, paddingTop: 15, paddingBottom: 2 },
  heroSecondaryText: { color: C.text, fontSize: 12, fontWeight: '700', flex: 1 },
  sectionHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12, marginTop: 3 },
  sectionTitle: { color: C.text, fontSize: 18, fontWeight: '900', letterSpacing: -0.4 },
  sectionSub: { color: C.muted, fontSize: 10, marginTop: 3 },
  countLabel: { color: C.faint, fontSize: 9, fontWeight: '900', letterSpacing: 0.8 },
  viewAll: { color: C.red, fontSize: 11, fontWeight: '800' },
  searchBox: { height: 44, borderRadius: 13, backgroundColor: C.panel, borderWidth: 1, borderColor: C.line, paddingHorizontal: 12, flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 12 },
  searchInput: { color: C.text, fontSize: 12, flex: 1, paddingVertical: 0 },
  toolsGrid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', marginBottom: 24 },
  toolCard: { width: '31.6%', minHeight: 111, padding: 10, backgroundColor: C.panel, borderRadius: 15, borderWidth: 1, borderColor: C.line, marginBottom: 9 },
  toolIcon: { width: 36, height: 36, borderRadius: 11, alignItems: 'center', justifyContent: 'center', marginBottom: 8 },
  toolName: { color: C.text, fontSize: 10, fontWeight: '800' },
  toolDetail: { color: C.faint, fontSize: 8, lineHeight: 11, marginTop: 4 },
  recentCard: { minHeight: 62, backgroundColor: C.panel, borderWidth: 1, borderColor: C.line, borderRadius: 14, paddingHorizontal: 11, paddingVertical: 9, flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 8 },
  recentOpen: { flexDirection: 'row', alignItems: 'center', gap: 10, flex: 1 },
  pdfBadge: { width: 38, height: 40, borderRadius: 10, alignItems: 'center', justifyContent: 'center', backgroundColor: C.badgeBg },
  recentTitle: { color: C.text, fontSize: 11, fontWeight: '800' },
  recentMeta: { color: C.faint, fontSize: 9, marginTop: 4 },
  moreButton: { width: 28, height: 34, alignItems: 'center', justifyContent: 'center' },
  emptyCard: { alignItems: 'center', justifyContent: 'center', padding: 25, borderRadius: 15, borderWidth: 1, borderColor: C.line, backgroundColor: C.panel, marginBottom: 10 },
  emptyTitle: { color: C.text, fontWeight: '800', fontSize: 13, marginTop: 9 },
  emptyText: { color: C.muted, fontSize: 10, textAlign: 'center', marginTop: 5, lineHeight: 16 },
  privacy: { color: C.faint, fontSize: 9, textAlign: 'center', marginTop: 10, lineHeight: 14, paddingHorizontal: 12 },
  bottomNav: { height: 61, flexDirection: 'row', justifyContent: 'space-around', alignItems: 'center', borderTopWidth: 1, borderTopColor: C.line, backgroundColor: C.panel },
  navItem: { alignItems: 'center', justifyContent: 'center', gap: 3, flex: 1 },
  navText: { color: C.faint, fontSize: 9, fontWeight: '700' },
  navActive: { color: C.red },
  viewerScreen: { flex: 1, paddingBottom: 5 },
  viewerHeader: { minHeight: 61, flexDirection: 'row', alignItems: 'center', gap: 9, paddingHorizontal: 12, borderBottomWidth: 1, borderBottomColor: C.line },
  viewerTitle: { color: C.text, fontSize: 12, fontWeight: '800' },
  viewerSub: { color: C.muted, fontSize: 9, marginTop: 3 },
  pdfCanvas: { flex: 1, marginHorizontal: 8, marginTop: 8, marginBottom: 7, borderRadius: 15, overflow: 'hidden', backgroundColor: C.pdfStage, minHeight: 230 },
  pdf: { flex: 1, width: SCREEN_W - 16, backgroundColor: C.pdfStage },
  inlineTextEditor: { position: 'absolute', zIndex: 20, elevation: 20, backgroundColor: 'rgba(255,255,255,0.98)', borderWidth: 1.5, borderColor: '#E9783D', borderRadius: 4, paddingHorizontal: 2, paddingVertical: 1, minWidth: 80 },
  inlineTextInput: { minHeight: 25, padding: 0, margin: 0, includeFontPadding: false, textAlignVertical: 'center' },
  inlineEditorActions: { flexDirection: 'row', justifyContent: 'flex-end', gap: 5, paddingTop: 3 },
  inlineCancel: { paddingHorizontal: 7, paddingVertical: 4, borderRadius: 5, backgroundColor: '#E9EDF2' },
  inlineActionText: { color: '#202633', fontSize: 10, fontWeight: '700' },
  inlineApply: { flexDirection: 'row', alignItems: 'center', gap: 3, paddingHorizontal: 8, paddingVertical: 4, borderRadius: 5, backgroundColor: '#E94F5D' },
  inlineApplyText: { color: '#FFFFFF', fontSize: 10, fontWeight: '800' },
  viewerError: { position: 'absolute', left: 12, right: 12, top: 70, alignItems: 'center', padding: 20, backgroundColor: C.panel, borderRadius: 14 },
  viewerErrorTitle: { color: C.text, fontSize: 14, fontWeight: '800', marginTop: 8 },
  viewerErrorText: { color: C.muted, fontSize: 10, textAlign: 'center', marginTop: 5 },
  editToolbar: { paddingTop: 9, paddingBottom: 9, backgroundColor: C.panel, borderTopWidth: 1, borderColor: C.line },
  editToolbarTop: { flexDirection: 'row', justifyContent: 'space-between', paddingHorizontal: 15, paddingBottom: 7 },
  toolbarTitle: { color: C.text, fontSize: 12, fontWeight: '900' },
  toolbarHint: { color: C.muted, fontSize: 9, marginTop: 3 },
  toolbarItemUnavailable: { opacity: 0.62 },
  toolbarPage: { color: C.faint, fontSize: 8, fontWeight: '800' },
  toolbarScroll: { paddingHorizontal: 9, gap: 4 },
  toolbarItem: { width: 66, height: 55, alignItems: 'center', justifyContent: 'center', gap: 5, borderRadius: 10, backgroundColor: C.card },
  toolbarItemText: { color: C.muted, fontSize: 8, fontWeight: '700' },
  editorBottom: { flexDirection: 'row', gap: 9, paddingHorizontal: 12, paddingTop: 9 },
  modalBackdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: 'rgba(0,0,0,0.68)' },
  modalSheet: { maxHeight: '88%', borderTopLeftRadius: 25, borderTopRightRadius: 25, backgroundColor: C.panel, paddingHorizontal: 18, paddingTop: 10, paddingBottom: 18, borderWidth: 1, borderColor: C.line },
  modalHandle: { width: 38, height: 4, borderRadius: 3, backgroundColor: C.faint, alignSelf: 'center', marginBottom: 15 },
  modalHeader: { flexDirection: 'row', alignItems: 'center', marginBottom: 12 },
  modalTitle: { color: C.text, fontSize: 18, fontWeight: '900' },
  modalSubtitle: { color: C.muted, fontSize: 10, marginTop: 3 },
  closeButton: { height: 35, width: 35, borderRadius: 11, backgroundColor: C.card2, alignItems: 'center', justifyContent: 'center' },
  modalScroll: { flexGrow: 0 },
  modalHint: { color: C.muted, fontSize: 10, lineHeight: 15, backgroundColor: C.card, borderRadius: 10, padding: 10, marginBottom: 10 },
  formField: { flex: 1, marginBottom: 11 },
  formLabel: { color: C.muted, fontSize: 10, fontWeight: '800', marginBottom: 6 },
  formInput: { minHeight: 43, maxHeight: 100, borderWidth: 1, borderColor: C.line, borderRadius: 11, paddingHorizontal: 11, paddingVertical: 9, color: C.text, backgroundColor: C.card, fontSize: 12 },
  twoColumns: { flexDirection: 'row', gap: 10 },
  modalActions: { flexDirection: 'row', gap: 9, paddingTop: 9 },
  busyOverlay: { ...StyleSheet.absoluteFillObject, backgroundColor: C.overlay, alignItems: 'center', justifyContent: 'center', zIndex: 50 },
  busyCard: { width: '82%', padding: 22, alignItems: 'center', backgroundColor: C.panel, borderRadius: 20, borderWidth: 1, borderColor: C.line },
  busyTitle: { color: C.text, fontWeight: '900', fontSize: 13, marginTop: 14 },
  busySub: { color: C.muted, fontSize: 10, marginTop: 6, textAlign: 'center' }
  });
}
