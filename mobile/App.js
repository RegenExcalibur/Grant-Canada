// SPDX-License-Identifier: Apache-2.0
import React, {useEffect, useState} from 'react';
import {Linking, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View} from 'react-native';
import {SafeAreaProvider, SafeAreaView} from 'react-native-safe-area-context';
const {createDiscovery, scopes, categories} = require('./discovery.cjs');

// No service, telemetry, applicant profile or government API is reachable from this screen.
export const discovery = createDiscovery(undefined, url => Linking.openURL(url));

const {guideFor} = require('./guides.cjs');
const {localeDefinitions, resolveLocale, googleTranslateUrl} = require('./locales.cjs');

function Choice({label, selected, change, languageTag}) {
  return <Pressable accessibilityRole="button" accessibilityState={{selected}} onPress={change}
    style={({focused, pressed}) => [s.choice, selected && s.selected, pressed && s.pressed, focused && s.focus]}>
    <Text accessibilityLanguage={languageTag} style={[s.choiceText, selected && s.selectedText]}>{label}</Text>
  </Pressable>;
}

function GuideBody({guide}) {
  const languageTag = guide.language === 'fr' ? 'fr-CA' : 'en-CA';
  const currency = new Intl.NumberFormat(languageTag, {maximumFractionDigits:0});
  const g = guide.figures;
  return <View style={s.guide}>
    {guide.fallback && <Text style={s.hint}>{guide.fallback}</Text>}
    <View accessibilityLanguage={languageTag} style={{direction:'ltr'}}>
      <Text accessibilityRole="header" style={s.label}>{guide.title}</Text>
      <Text style={s.hint}>{guide.nonOfficial}</Text>
      {guide.sections.map(section=><View key={section.key} style={s.guideSection}>
        <Text accessibilityRole="header" style={s.label}>{section.title}</Text>
        <Text style={s.guideText}>{section.body}</Text>
      </View>)}
      {g && <View style={s.guideSection}>
        <Text accessibilityRole="header" style={s.label}>{g.year}</Text>
        <Text style={s.guideText}>{g.cap}</Text>
        <Text style={s.hint}>{g.table}</Text>
        {g.rows.map(([family,max,cutoff])=><Text key={family} style={s.incomeRow}>
          {g.family} {family}{family===7?'+':''} · {g.max}: {currency.format(max)} · {g.cutoff}: {currency.format(cutoff)}
        </Text>)}
      </View>}
      {guide.expired&&<Text style={s.hint}>{guide.expired}</Text>}
      <Text style={s.hint}>{guide.dateLabel} {guide.checkedOn}</Text>
    </View>
  </View>;
}

function FundingScreen({service = discovery}) {
  const [language, setLanguage] = useState('en');
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('all');
  const [scope, setScope] = useState('all');
  const [failure, setFailure] = useState('');
  const [expandedGuide, setExpandedGuide] = useState('');
  const [showLanguages, setShowLanguages] = useState(false);
  const locale = resolveLocale(language);
  const t = locale.copy;
  const rtl = locale.direction === 'rtl';
  useEffect(() => {
    if (Platform.OS === 'web' && typeof document !== 'undefined') {
      document.documentElement.lang = locale.htmlLanguage;
      document.documentElement.dir = locale.direction;
    }
  }, [locale]);
  const rows = service.find({language:locale.sourceLanguage, query, category, scope, localizedLabels:locale.labels});
  const reset = () => {setQuery(''); setCategory('all'); setScope('all'); setFailure(''); setExpandedGuide('');};
  return <SafeAreaView style={s.safe}>
    <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={s.scroll}>
      <View style={s.container} accessibilityLanguage={locale.languageTag}>
        <View style={s.top}>
          <View style={s.brand}><View style={s.dot} /><Text style={s.wordmark}>{t.mark}</Text></View>
          <Pressable accessibilityRole="button" accessibilityLabel={t.switch}
            onPress={() => {setLanguage(language === 'en' ? 'fr' : 'en'); setFailure(''); setShowLanguages(false);}}
            style={({focused}) => [s.language, focused && s.focus]}>
            <Text style={s.languageText}>{t.lang}</Text>
          </Pressable>
        </View>
        <Pressable accessibilityRole="button" accessibilityState={{expanded:showLanguages}}
          onPress={() => setShowLanguages(!showLanguages)}
          style={({focused}) => [s.language, s.reset, focused && s.focus]}>
          <Text style={s.languageText}>{t.languageMenu} · {locale.name}</Text>
        </Pressable>
        {showLanguages && <View style={s.languagePanel}>
          <Text accessibilityRole="header" style={s.label}>{t.languageMenu}</Text>
          <View style={s.options}>{localeDefinitions.map(option =>
            <Choice key={option.id} label={option.name} languageTag={option.languageTag} selected={language === option.id}
              change={() => {setLanguage(option.id); setFailure(''); setShowLanguages(false);}}/>
          )}</View>
          <Text style={s.hint}>{t.googleTip}</Text>
          <Pressable accessibilityRole="link" accessibilityLabel="Google Translate"
            onPress={async () => {try {await Linking.openURL(googleTranslateUrl());} catch {setFailure('translation');}}}
            style={({focused}) => [s.language, s.reset, focused && s.focus]}>
            <Text style={s.languageText}>Google Translate ↗</Text>
          </Pressable>
          {failure === 'translation' && <Text accessibilityRole="alert" style={s.hint}>{t.failed}</Text>}
        </View>}
        <View style={s.hero}>
          <Text style={s.kicker}>{t.pilot}</Text>
          <Text accessibilityRole="header" style={s.title}>{t.title}</Text>
          <Text style={s.heroBody}>{t.intro}</Text>
          <Text style={s.heroNotice}>{t.notice}</Text>
          {locale.preview && <Text style={s.heroNotice}>{t.translationNotice}</Text>}
        </View>
        <View style={s.controls}>
          <Text style={s.label}>{t.search}</Text>
          <TextInput accessibilityLabel={t.search} value={query} onChangeText={setQuery} maxLength={100}
            autoCorrect={false} autoComplete="off" placeholder={t.example} placeholderTextColor="#46586a" style={[s.input, rtl && s.rtlInput]}/>
          <Text style={s.hint}>{t.privacy}</Text>
          <Text accessibilityRole="header" style={s.label}>{t.audience}</Text>
          <View style={s.options}>{['all', ...categories].map(key =>
            <Choice key={key} label={t[key]} selected={category === key} change={() => setCategory(key)}/>
          )}</View>
          <Text accessibilityRole="header" style={s.label}>{t.jurisdiction}</Text>
          <View style={s.options}>{['all', ...scopes].map(key =>
            <Choice key={key} label={t[key]} selected={scope === key} change={() => setScope(key)}/>
          )}</View>
          <Pressable accessibilityRole="button" onPress={reset}
            style={({focused}) => [s.language, s.reset, focused && s.focus]}>
            <Text style={s.languageText}>{t.reset}</Text>
          </Pressable>
        </View>
        <View style={s.results}>
          <Text accessibilityRole="header" accessibilityLiveRegion="polite" style={s.resultTitle}>{t.results} · {rows.length}</Text>
          <Text style={s.hint}>{t.limitations}</Text>
          {!rows.length && <Text accessibilityLiveRegion="polite" style={s.empty}>{t.empty}</Text>}
          {rows.map(record => {
            const source = service.source(record.id, locale.sourceLanguage);
            const title = locale.labels[record.id] ?? record.label[locale.sourceLanguage];
            const guide = guideFor(record.id, language);
            const expanded = record.id === expandedGuide;
            return <View key={record.id} style={s.card}>
              <Text style={s.cardLabel}>{t.tag}  ·  {t[record.scope]}</Text>
              <Text accessibilityRole="header" style={s.cardTitle}>{title}</Text>
              <Text style={s.hint}>{record.publisher}  ·  {t.reviewed} {record.reviewedOn}</Text>
              {guide && <Pressable accessibilityRole="button" accessibilityState={{expanded}}
                accessibilityLabel={(expanded?guide.close:guide.open) + ' : ' + title}
                onPress={()=>setExpandedGuide(expanded?'':record.id)}
                style={({focused})=>[s.language,s.reset,focused&&s.focus]}>
                <Text style={s.languageText}>{expanded?guide.close:guide.open} {expanded?'−':'+'}</Text>
              </Pressable>}
              {guide && expanded && <GuideBody guide={guide}/>}
              {language !== 'en' && source?.language === 'en' && <Text style={s.hint}>{t.enOnly}</Text>}
              <Pressable accessibilityRole="link" accessibilityLabel={t.external + ' : ' + title}
                onPress={async () => {setFailure(''); if (!await service.open(record.id, locale.sourceLanguage)) setFailure(record.id);}}
                style={({focused}) => [s.language, s.reset, focused && s.focus]}>
                <Text style={s.languageText}>{t.external} ↗</Text>
              </Pressable>
              {failure === record.id && <Text accessibilityRole="alert" style={s.hint}>{t.failed}</Text>}
            </View>;
          })}
        </View>
        <Text style={s.footer}>{t.footer}</Text>
      </View>
    </ScrollView>
  </SafeAreaView>;
}
export default function App(){
  return <SafeAreaProvider><FundingScreen /></SafeAreaProvider>;
}

const ink = '#192b43', ocean = '#102a43', action = '#184b77', gold = '#f5ca72', paper = '#f4f6fa';
const s = StyleSheet.create({
  safe:{flex:1,backgroundColor:paper},scroll:{alignItems:'center'},
  container:{width:'100%',maxWidth:800,paddingHorizontal:16,paddingBottom:30},
  top:{paddingVertical:8,flexDirection:'row',justifyContent:'space-between',alignItems:'center',gap:8},
  brand:{flex:1,flexDirection:'row',alignItems:'center',gap:8},
  dot:{width:12,height:12,backgroundColor:'#8a2c52',transform:[{rotate:'45deg'}]},
  wordmark:{flexShrink:1,fontWeight:'800',letterSpacing:1,color:ink},
  language:{minHeight:48,justifyContent:'center',alignSelf:'flex-start',paddingHorizontal:8,borderRadius:4},
  languageText:{fontSize:16,color:action,textDecorationLine:'underline',fontWeight:'700'},
  hero:{backgroundColor:ocean,borderRadius:16,padding:22,borderLeftWidth:4,borderLeftColor:gold},
  kicker:{fontSize:13,fontWeight:'800',letterSpacing:1,color:gold},
  title:{fontSize:34,lineHeight:41,color:'#ffffff',fontWeight:'800',marginTop:9},
  heroBody:{fontSize:17,lineHeight:24,color:'#ffffff',marginTop:8},
  heroNotice:{color:'#edf1f8',lineHeight:20,marginTop:14},
  controls:{paddingTop:18,gap:9},
  label:{fontSize:16,fontWeight:'800',color:ink},
  input:{width:'100%',minHeight:48,backgroundColor:'#ffffff',padding:12,borderWidth:1,
    borderColor:'#61758a',borderRadius:8,color:ink,fontSize:16},
  hint:{fontSize:14,lineHeight:20,color:'#374b61'},
  options:{flexDirection:'row',flexWrap:'wrap',gap:7},
  choice:{minHeight:48,paddingHorizontal:12,paddingVertical:8,justifyContent:'center',
    maxWidth:'100%',borderRadius:9,borderWidth:1,borderColor:'#61758a',backgroundColor:'#fff'},
  choiceText:{color:ink,fontSize:15,fontWeight:'600'},
  selected:{backgroundColor:action,borderColor:action},selectedText:{color:'#fff'},
  pressed:{opacity:.85},focus:{borderColor:'#8a2c52',borderWidth:3},
  reset:{paddingHorizontal:0},
  guide:{backgroundColor:'#f4f6fa',padding:12,borderRadius:8},
  guideSection:{marginTop:10,marginBottom:4,gap:4},
  guideText:{fontSize:16,lineHeight:24,color:ink},
  incomeRow:{fontSize:14,lineHeight:21,color:ink,paddingTop:6},
  languagePanel:{backgroundColor:'#ffffff',borderRadius:10,padding:12,gap:8,marginBottom:12},
  rtlInput:{textAlign:'right',writingDirection:'rtl'},
  results:{gap:10},resultTitle:{fontSize:24,fontWeight:'800',color:ink},
  card:{padding:16,backgroundColor:'#fff',borderRadius:12,borderWidth:1,borderColor:'#b4c2d0',gap:5},
  cardLabel:{fontSize:12,color:'#54314d',fontWeight:'800'},
  cardTitle:{fontSize:21,fontWeight:'800',color:ink},
  empty:{paddingVertical:15,color:ink},footer:{fontSize:14,color:ink,marginTop:25},
});
