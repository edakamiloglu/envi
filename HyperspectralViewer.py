import sys
import numpy as np
import spectral.io.envi as envi
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtGui import QImage, QPixmap

class HyperspectralViewer(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        self.data_cube = None 
        self.wavelengths = None

        self.setWindowTitle("Hiperspektral İnceleme")
        self.setGeometry(100, 100, 600, 650) 
        self.main_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(self.main_widget)
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)
        
        self.btn_open = QtWidgets.QPushButton("ENVI Verisi Yükle (.hdr)")
        self.btn_open.setMinimumHeight(40)
        self.btn_open.clicked.connect(self.open_envi) 
        self.layout.addWidget(self.btn_open)

        self.image_label = QtWidgets.QLabel("Görüntü burada belirecek")
        self.image_label.setAlignment(QtCore.Qt.AlignCenter)
        self.image_label.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self.image_label.setStyleSheet("background-color: #e0e0e0; border: 1px solid black;")
        self.layout.addWidget(self.image_label)
        
        self.slider_layout = QtWidgets.QHBoxLayout()
        
        self.band_label = QtWidgets.QLabel("Bant: 0")
        self.band_label.setMinimumWidth(80)
        
        self.band_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.band_slider.setEnabled(False) 
        self.band_slider.valueChanged.connect(self.update_image) 
        
        self.slider_layout.addWidget(self.band_label)
        self.slider_layout.addWidget(self.band_slider)
        self.layout.addLayout(self.slider_layout)

        self.info_label = QtWidgets.QLabel("Lütfen incelemek istediğiniz veriyi yükleyin.")
        self.info_label.setAlignment(QtCore.Qt.AlignCenter)
        self.image_label.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Ignored)
        self.image_label.setMinimumSize(200, 200)
        
        self.image_label.setStyleSheet("background-color: #e0e0e0; border: 1px solid black;")
        self.layout.addWidget(self.image_label)
        self.info_label.setMaximumHeight(50)
        self.layout.addWidget(self.info_label) 

    def open_envi(self):
        hdr_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Open ENVI header (.hdr)",
            "",
            "ENVI header (*.hdr);;All files (*)"
        )     

        if hdr_path:
            try:
                self.info_label.setText(f"Veri yükleniyor.\n{hdr_path}")
                QtWidgets.QApplication.processEvents() 
                
                img = envi.open(hdr_path)
                self.data_cube = img.load() 
                
                if 'wavelength' in img.metadata:
                    self.wavelengths = np.array([float(w) for w in img.metadata['wavelength']])
                
                shape = self.data_cube.shape
                bands = shape[2]
                
                msg = f"Yüklendi.\nBoyut: {shape[0]}x{shape[1]} Piksel\nToplam Bant: {bands}"
                self.info_label.setText(msg)
                
                self.band_slider.setEnabled(True)
                self.band_slider.blockSignals(True) 
                self.band_slider.setMinimum(0)
                self.band_slider.setMaximum(bands - 1)
                self.band_slider.setValue(bands // 2)
                self.band_slider.blockSignals(False)
                
                self.update_image()
                
            except Exception as e:
                self.info_label.setText(f"Yükleme sırasında hata oluştu:\n{e}")
    
    def update_image(self):
        if self.data_cube is None:
            return
        
        secilen_bant = self.band_slider.value()
        
        # KRİTİK DÜZELTME 1: np.squeeze() ile matristeki gereksiz '1' boyutunu eziyoruz
        goruntu_2d = np.squeeze(self.data_cube[:, :, secilen_bant])
        
        
        dalga_boyu_bilgisi = f"Bant: {secilen_bant}"
        if self.wavelengths is not None:
            dalga_boyu_bilgisi += f" ({self.wavelengths[secilen_bant]:.2f} nm)"
        self.band_label.setText(dalga_boyu_bilgisi)
        
        p2, p98 = np.percentile(goruntu_2d, (2, 98))
        goruntu_2d_norm = np.clip((goruntu_2d - p2) / (p98 - p2 + 1e-8), 0, 1)
        
        goruntu_8bit = (goruntu_2d_norm * 255).astype(np.uint8).copy()
        
        # KRİTİK DÜZELTME 2: Matrisin sadece ilk 2 boyutunu (Height, Width) alıyoruz
        height, width = goruntu_8bit.shape[:2]
        bytes_per_line = width
        qimage = QImage(goruntu_8bit.data, width, height, bytes_per_line, QImage.Format_Grayscale8)
        
        pixmap = QPixmap.fromImage(qimage)
        scaled_pixmap = pixmap.scaled(self.image_label.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.FastTransformation)
        self.image_label.setPixmap(scaled_pixmap)

    def resizeEvent(self, event):
        if self.data_cube is not None:
            self.update_image()
        super().resizeEvent(event)

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    viewer = HyperspectralViewer()
    viewer.show()
    sys.exit(app.exec_())