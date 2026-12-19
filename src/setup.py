from setuptools import setup
import setup_translate

pkg = 'Extensions.PiconManager'
setup(name='enigma2-plugin-extensions-piconmanager',
       version='3.0',
       description='Picon Manager: manage your picons directly on the box',
       package_dir={pkg: 'PiconManager'},
       packages=[pkg],
       package_data={pkg: ['*.png', 'pic/*.png', 'locale/*/LC_MESSAGES/*.mo']},
       cmdclass=setup_translate.cmdclass,  # for translation
      )
