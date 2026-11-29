const b = require('./bib.js');
const keep = ['ln07','lz11','zlz09','aa03','jac12','ylc15','roz21','shc18','hag08','har20','vir20','ped11'];
const out = {}; keep.forEach(k => { out[k] = b[k]; });
module.exports = {
  ...out,
  zlz09: 'Zhou T., Lü L., Zhang Y.-C. Predicting missing links via local information. The European Physical Journal B. 2009. Vol. 71, No. 4. P. 623–630. DOI: 10.1140/epjb/e2009-00335-8.',
  jac12: 'Jaccard P. The distribution of the flora in the alpine zone. New Phytologist. 1912. Vol. 11, No. 2. P. 37–50. DOI: 10.1111/j.1469-8137.1912.tb05611.x.',
  ylc15: 'Yang Y., Lichtenwalter R. N., Chawla N. V. Evaluating link prediction methods. Knowledge and Information Systems. 2015. Vol. 45, No. 3. P. 751–782. DOI: 10.1007/s10115-014-0789-0.',
  roz21: 'Rozemberczki B., Allen C., Sarkar R. Multi-scale attributed node embedding. Journal of Complex Networks. 2021. Vol. 9, No. 2. Article cnab014. DOI: 10.1093/comnet/cnab014.',
  shc18: 'Shchur O., Mumme M., Bojchevski A., Günnemann S. Pitfalls of graph neural network evaluation. Relational Representation Learning Workshop (R2L 2018), NeurIPS 2018. 2018. arXiv:1811.05868.',
  hag08: 'Hagberg A. A., Schult D. A., Swart P. J. Exploring network structure, dynamics, and function using NetworkX. Proceedings of the 7th Python in Science Conference (SciPy 2008). 2008. P. 11–15.',
  ped11: 'Pedregosa F., Varoquaux G., Gramfort A. et al. Scikit-learn: Machine learning in Python. Journal of Machine Learning Research. 2011. Vol. 12, No. 85. P. 2825–2830.',
  cor22: 'Cormen T. H., Leiserson C. E., Rivest R. L., Stein C. Introduction to Algorithms. 4th ed. Cambridge, MA : The MIT Press, 2022. ISBN 978-0-262-04630-5.',
  kt06: 'Kleinberg J., Tardos É. Algorithm Design. Boston : Pearson/Addison-Wesley, 2006. 838 p. ISBN 0-321-29535-8.',
  new18: 'Newman M. E. J. Networks. 2nd ed. Oxford : Oxford University Press, 2018. ISBN 978-0-19-880509-0.',
  li23: 'Li J., Shomer H., Mao H., Zeng S., Ma Y., Shah N., Tang J., Yin D. Evaluating graph neural networks for link prediction: current pitfalls and new benchmarking. Advances in Neural Information Processing Systems 36 (NeurIPS 2023), Datasets and Benchmarks Track. 2023. arXiv:2306.10453.',
  yun21: 'Yun S., Kim S., Lee J., Kang J., Kim H. J. Neo-GNNs: neighborhood overlap-aware graph neural networks for link prediction. Advances in Neural Information Processing Systems 34 (NeurIPS 2021). 2021. P. 13683–13694.',
  zhu21: 'Zhu Z., Zhang Z., Xhonneux L.-P., Tang J. Neural Bellman-Ford networks: a general graph neural network framework for link prediction. Advances in Neural Information Processing Systems 34 (NeurIPS 2021). 2021.',
  dwi23: 'Dwivedi V. P., Joshi C. K., Luu A. T., Laurent T., Bengio Y., Bresson X. Benchmarking graph neural networks. Journal of Machine Learning Research. 2023. Vol. 24, No. 43. P. 1–48.',
  har20: 'Harris C. R., Millman K. J., van der Walt S. J. et al. Array programming with NumPy. Nature. 2020. Vol. 585, No. 7825. P. 357–362. DOI: 10.1038/s41586-020-2649-2.',
  mck10: 'McKinney W. Data structures for statistical computing in Python. Proceedings of the 9th Python in Science Conference (SciPy 2010). 2010. P. 56–61. DOI: 10.25080/Majora-92bf1922-00a.',
  hun07: 'Hunter J. D. Matplotlib: A 2D graphics environment. Computing in Science & Engineering. 2007. Vol. 9, No. 3. P. 90–95. DOI: 10.1109/MCSE.2007.55.',
  vir20: 'Virtanen P., Gommers R., Oliphant T. E. et al. SciPy 1.0: fundamental algorithms for scientific computing in Python. Nature Methods. 2020. Vol. 17, No. 3. P. 261–272. DOI: 10.1038/s41592-019-0686-2.',
};
