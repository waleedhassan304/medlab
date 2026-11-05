const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  printReceipt: (htmlData) => ipcRenderer.send('print-receipt', htmlData),
  scanBarcode: () => ipcRenderer.invoke('scan-barcode'),
  platform: process.platform,
});

