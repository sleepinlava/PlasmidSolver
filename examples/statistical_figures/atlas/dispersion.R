# Fixed synthetic two-group demonstration. No repeated measures or matching.
suppressPackageStartupMessages(library(vegan))
set.seed(92417)
tab <- read.delim("data/tables/plasmid_abundance.tsv")
meta <- read.delim("data/samples.tsv")
stopifnot(!anyDuplicated(tab[c("sample_id","plasmid_id")]), !anyDuplicated(meta$sample_id),
          nrow(tab)==nrow(meta)*length(unique(tab$plasmid_id)),setequal(meta$sample_id,tab$sample_id))
m <- as.matrix(xtabs(coverage ~ sample_id + plasmid_id,tab))[meta$sample_id,,drop=FALSE]
stopifnot(all(is.finite(m)),all(m>=0), all(rowSums(m)>0))
D <- list(Bray=vegdist(m/rowSums(m),"bray"), Jaccard=vegdist(m,"jaccard",binary=TRUE))
ref <- as.matrix(read.delim("data/11_diversity/candidate_plasmid_contigs/bray_curtis_matrix.tsv",row.names=1))
stopifnot(max(abs(ref-as.matrix(D$Bray)))<5.01e-7)
perm <- permute::shuffleSet(nrow(meta), nset=4999)
res <- list()
for (k in names(D)) {
  d <- D[[k]]
  a <- adonis2(d ~ group, data=meta, permutations=perm)
  b <- betadisper(d,factor(meta$group),type="median",bias.adjust=TRUE)
  p <- permutest(b,permutations=perm)
  meta[[k]] <- b$distances[meta$sample_id]
  res[[k]] <- data.frame(metric=k,test=c("PERMANOVA","PERMDISP"),df1=1,df2=nrow(meta)-2,
                    F=c(a$F[1],p$tab$F[1]),R2=c(a$R2[1],NA),p=c(a[1,"Pr(>F)"],p$tab[1,"Pr(>F)"]),permutations=nrow(perm))
  null <- attr(a,"F.perm")
  stopifnot(length(null)==nrow(perm))
  write.table(data.frame(pseudo_F=as.numeric(null)),paste0("source/F21_null_",k,".tsv"),row.names=FALSE,sep="\t",quote=FALSE)
}
out <- do.call(rbind,res)
out$q <- p.adjust(out$p,method="BH")
write.table(out,"source/F21_tests.tsv",row.names=FALSE,sep="\t",quote=FALSE)
write.table(meta,"source/F21_dispersion.tsv",row.names=FALSE,sep="\t",quote=FALSE)
print(out)
