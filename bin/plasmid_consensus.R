#!/usr/bin/env Rscript
# Candidate selection with explicit positive, negative and unknown evidence.
# Legacy consensus filenames are retained; the four-tool default is tiered.
# Unknown tools are not conflicts. Voting uses the configured active-tool denominator.
# --expected-tools pins the configured tool set: a configured tool whose
# predictions never arrived (e.g. its process failed) stays active with every
# contig "unknown" — never a positive or negative vote, and the denominator
# is not silently reduced.
suppressPackageStartupMessages({
  library(Biostrings)
  library(data.table)
})

ID_COLUMNS <- c("contig_id", "contig", "seq_name", "sequence", "qseqid", "id", "name", "ID")
SCORE_COLUMNS <- c("plasmid_score", "plasme_score", "plasx_score", "score", "probability", "prob")
CLASS_COLUMNS <- c("classification", "prediction", "label", "class", "verdict")
POSITIVE_LABELS <- c("plasmid", "1", "true", "yes", "positive", "plas")
NEGATIVE_LABELS <- c("chromosome", "chromosomal", "0", "false", "no", "negative",
                     "non plasmid", "not plasmid")
METHOD_CHOICES <- c("tiered", "intersection", "majority_vote", "weighted_vote", "single_tool")
DEFAULT_WEIGHTS <- "genomad:0.6,platon:0.15,plasme:0.15,plasx:0.1"
# Fixed ensemble column order in the consensus table (plasmidEC-style); a
# tool that did not run gets "NA" in its column.
ENSEMBLE_TOOLS <- c("genomad", "plasme", "plasx", "platon")

die <- function(msg) {
  cat(msg, "\n", file = stderr(), sep = "")
  quit(save = "no", status = 2L, runLast = FALSE)
}

py_repr <- function(x) {
  if (grepl("'", x, fixed = TRUE) && !grepl('"', x, fixed = TRUE)) paste0('"', x, '"') else paste0("'", x, "'")
}

parse_cli <- function(argv, spec) {
  opts <- lapply(spec, function(s) s$default)
  names(opts) <- names(spec)
  i <- 1L
  n <- length(argv)
  while (i <= n) {
    tok <- argv[i]
    if (!startsWith(tok, "--")) die(paste0("unrecognized argument: '", tok, "'"))
    body <- substr(tok, 3L, nchar(tok))
    eq <- regexpr("=", body, fixed = TRUE)
    if (eq > 0L) {
      flag <- substr(body, 1L, eq - 1L)
      inline <- substr(body, eq + 1L, nchar(body))
      has_inline <- TRUE
    } else {
      flag <- body
      inline <- ""
      has_inline <- FALSE
    }
    dest <- gsub("-", "_", flag, fixed = TRUE)
    if (!dest %in% names(spec)) die(paste0("unrecognized arguments: --", flag))
    entry <- spec[[dest]]
    if (entry$mode == "multi") {
      vals <- if (has_inline) inline else character(0)
      j <- i + 1L
      while (j <= n && !startsWith(argv[j], "--")) {
        vals <- c(vals, argv[j])
        j <- j + 1L
      }
      i <- j - 1L
      if (length(vals) == 0L) die(paste0("argument --", flag, ": expected at least one argument"))
      if (isTRUE(entry$append)) opts[[dest]] <- c(opts[[dest]], vals) else opts[[dest]] <- vals
    } else {
      if (has_inline) {
        v <- inline
      } else {
        if (i + 1L > n || startsWith(argv[i + 1L], "--")) die(paste0("argument --", flag, ": expected one argument"))
        v <- argv[i + 1L]
        i <- i + 1L
      }
      opts[[dest]] <- v
    }
    i <- i + 1L
  }
  missing <- character(0)
  for (nm in names(spec)) {
    if (isTRUE(spec[[nm]]$required)) {
      val <- opts[[nm]]
      if (is.null(val) || length(val) == 0L || (is.character(val) && !all(nzchar(val)))) {
        missing <- c(missing, paste0("--", gsub("_", "-", nm, fixed = TRUE)))
      }
    }
  }
  if (length(missing) > 0L) die(paste0("the following arguments are required: ", paste(missing, collapse = ", ")))
  opts
}

count_char <- function(s, ch) {
  nchar(s) - nchar(gsub(ch, "", s, fixed = TRUE))
}

sniff_table <- function(path) {
  lines <- readLines(path, warn = FALSE)
  text <- paste0(paste(lines, collapse = "\n"), "\n")
  if (!nzchar(trimws(text))) return(data.table())
  first <- lines[[1L]]
  delimiter <- if (count_char(first, ",") > count_char(first, "\t")) "," else "\t"
  fread(text = text, sep = delimiter, colClasses = "character",
        stringsAsFactors = FALSE, na.strings = NULL)
}

pick_column <- function(fieldnames, candidates) {
  lowered <- tolower(fieldnames)
  for (cand in candidates) {
    idx <- match(tolower(cand), lowered)
    if (!is.na(idx)) return(fieldnames[idx])
  }
  NULL
}

parse_classification <- function(value, tool_id, path, line_number) {
  if (is.null(value) || is.na(value)) value <- ""
  normalized <- tolower(trimws(value))
  normalized <- gsub("[[:space:]_-]+", " ", normalized)
  if (normalized %in% POSITIVE_LABELS) return(TRUE)
  if (normalized %in% NEGATIVE_LABELS) return(FALSE)
  die(sprintf("Unsupported classification label %s from %s at %s:%d",
              py_repr(value), tool_id, path, line_number))
}

to_score <- function(x) {
  if (is.null(x) || is.na(x) || !nzchar(trimws(x))) return(1.0)
  v <- suppressWarnings(as.numeric(x))
  if (is.na(v)) 1.0 else v
}

empty_calls <- function() {
  list(id = character(), score = numeric(), is_plasmid = logical(),
       raw_class = character(), evidence = character(), source_score = character())
}

tier_threshold <- function(text, flag) {
  value <- suppressWarnings(as.numeric(text))
  if (!is.finite(value) || value < 0 || value > 1)
    die(sprintf("--%s requires a finite number in [0,1]", flag))
  value
}

# Only PLASMe-only Transformer hits need a score. Never impute missing
# evidence from a generic score or from the positive-list default of 1.
tiered_calls <- function(count, m_positive, length_bp, evidence, raw_score, short, long) {
  cutoff <- ifelse(length_bp < 1000L, short, long)
  score <- suppressWarnings(as.numeric(raw_score))
  eligible <- count == 1L & m_positive & evidence %in% "Transformer"
  valid <- is.finite(score) & score >= 0 & score <= 1
  tier <- rep("not_selected", length(count))
  tier[count >= 3L] <- "A"
  tier[count == 2L & m_positive] <- "B"
  tier[eligible & valid & score >= cutoff] <- "C"
  data.frame(candidate_tier = tier, plasme_evidence = evidence,
             plasme_source_score = raw_score, tier_c_threshold = ifelse(eligible, cutoff, NA_real_),
             stringsAsFactors = FALSE)
}

# PlasX emits every contig with a probability, not a positive-only collection.
# Fixed upstream README recommends score > 0.5; equality is not positive.
parse_plasx <- function(path) {
  dt <- sniff_table(path)
  if (!all(c("contig", "score") %in% names(dt)))
    die(paste0("PlasX predictions require contig and score columns: ", path))
  ids <- trimws(dt$contig)
  check_unique_ids(ids, path, "PlasX prediction data")
  bad <- which(is.na(ids) | !nzchar(ids))
  if (length(bad)) die(sprintf("Empty PlasX contig ID at %s:%d", path, bad[1L] + 1L))
  score <- suppressWarnings(as.numeric(dt$score))
  bad <- which(!is.finite(score) | score < 0 | score > 1)
  if (length(bad)) {
    i <- bad[1L]
    die(sprintf("Invalid PlasX score %s at %s:%d: expected a finite probability in [0,1]",
                py_repr(dt$score[i]), path, i + 1L))
  }
  list(id = ids, score = score, is_plasmid = score > 0.5,
       raw_class = ifelse(score > 0.5, "plasmid", "not_called_plasmid"))
}

check_unique_ids <- function(ids, path, kind) {
  nonempty <- which(!is.na(ids) & nzchar(ids))
  repeated <- anyDuplicated(ids[nonempty])
  if (repeated) {
    second <- nonempty[repeated]
    first <- match(ids[second], ids)
    die(sprintf("Duplicate ID '%s' in %s: %s record %d; first seen at record %d",
                ids[second], path, kind, second, first))
  }
}

parse_generic_predictions <- function(path, tool_id) {
  dt <- sniff_table(path)
  out <- empty_calls()
  if (nrow(dt) == 0L) return(out)
  fields <- names(dt)
  id_col <- pick_column(fields, ID_COLUMNS)
  if (is.null(id_col)) id_col <- fields[1L]
  score_col <- pick_column(fields, SCORE_COLUMNS)
  class_col <- pick_column(fields, CLASS_COLUMNS)
  ids <- trimws(dt[[id_col]])
  check_unique_ids(ids, path, "prediction data")
  keep <- which(!is.na(ids) & nzchar(ids))
  out$id <- ids[keep]
  out$score <- if (is.null(score_col)) rep(1, length(keep)) else
    vapply(dt[[score_col]][keep], to_score, numeric(1), USE.NAMES = FALSE)
  out$raw_class <- if (is.null(class_col)) rep("plasmid", length(keep)) else dt[[class_col]][keep]
  out$is_plasmid <- vapply(keep, function(i) {
    if (is.null(class_col)) TRUE else parse_classification(dt[[class_col]][i], tool_id, path, i + 1L)
  }, logical(1))
  if (tool_id == "plasme") {
    field <- function(key) {
      if (key %in% fields) trimws(dt[[key]][keep]) else rep(NA_character_, length(keep))
    }
    out$evidence <- field("evidence")
    out$source_score <- field("source_score")
    if ("source_score" %in% fields)
      out$score <- suppressWarnings(as.numeric(out$source_score))
  }
  out
}

parse_genomad <- function(path) {
  dt <- sniff_table(path)
  if (nrow(dt) == 0L) return(empty_calls())
  id_col <- pick_column(names(dt), "seq_name")
  if (is.null(id_col)) id_col <- names(dt)[1L]
  score_col <- pick_column(names(dt), "plasmid_score")
  ids <- trimws(dt[[id_col]])
  check_unique_ids(ids, path, "geNomad data")
  keep <- which(!is.na(ids) & nzchar(ids))
  scores <- if (is.null(score_col)) rep(1, length(keep)) else
    vapply(dt[[score_col]][keep], to_score, numeric(1), USE.NAMES = FALSE)
  list(id = ids[keep], score = scores, is_plasmid = rep(TRUE, length(keep)),
       raw_class = rep("plasmid", length(keep)))
}

read_fasta_dss <- function(path) {
  dss <- tryCatch(
    readDNAStringSet(path),
    error = function(e) die(paste0("Cannot read FASTA ", path, ": ", conditionMessage(e)))
  )
  check_unique_ids(fasta_ids(dss), path, "FASTA")
  empty <- which(width(dss) == 0L)
  if (length(empty) > 0L)
    die(sprintf("Empty FASTA sequence '%s' in %s record %d",
                fasta_ids(dss)[empty[1L]], path, empty[1L]))
  dss
}

fasta_ids <- function(dss) {
  vapply(names(dss), function(h) {
    h <- trimws(h)
    sub("[[:space:]].*$", "", h)
  }, character(1), USE.NAMES = FALSE)
}

identify_extra <- function(path) {
  name <- tolower(basename(path))
  # Sample IDs may contain tool names; only the producer's final suffix identifies it.
  if (grepl("\\.plasme\\.(tsv|csv)(\\.gz)?$", name)) return("plasme")
  if (grepl("\\.plasx\\.(tsv|csv)(\\.gz)?$", name)) return("plasx")
  if (grepl("\\.platon\\.(tsv|csv)(\\.gz)?$", name)) return("platon")
  if (grepl("\\.scapp\\.(fa|fna|fasta)(\\.gz)?$", name) ||
      grepl("(^|[._-])confident_cycs\\.(fa|fna|fasta)(\\.gz)?$", name))
    die(paste0("SCAPP support has been removed; unsupported prediction source: ", path))
  NULL
}

parse_weights <- function(spec) {
  weights <- list()
  if (is.null(spec) || !nzchar(trimws(spec))) return(weights)
  if (grepl("(^|,)[[:space:]]*(,|$)", spec))
    die(paste0("Invalid consensus weights: empty item in ", py_repr(spec)))
  for (item in strsplit(spec, ",", fixed = TRUE)[[1L]]) {
    parts <- strsplit(item, ":", fixed = TRUE)[[1L]]
    if (count_char(item, ":") != 1L || length(parts) != 2L)
      die(paste0("Invalid consensus weights: expected tool:value in ", py_repr(item)))
    key <- trimws(parts[1L])
    if (key == "scapp") die("SCAPP support has been removed; remove scapp from consensus weights")
    if (!key %in% ENSEMBLE_TOOLS)
      die(paste0("Invalid consensus weights: unknown tool in ", py_repr(item)))
    if (key %in% names(weights))
      die(paste0("Invalid consensus weights: duplicate tool in ", py_repr(item)))
    val <- suppressWarnings(as.numeric(trimws(parts[2L])))
    if (!is.finite(val) || val < 0)
      die(paste0("Invalid consensus weights: expected finite nonnegative value in ", py_repr(item)))
    weights[[key]] <- val
  }
  weights
}

weight_of <- function(weights, tool) {
  w <- weights[[tool]]
  if (is.null(w)) 1.0 else w
}

# Join columns once per tool. Repeated named-list lookups over an entire
# metagenome would make both parsing and voting quadratic in contig count.
tool_names <- function(mask) {
  result <- rep("", nrow(mask))
  for (tool in colnames(mask)) {
    use <- mask[, tool]
    result[use] <- ifelse(nzchar(result[use]), paste0(result[use], ";", tool), tool)
  }
  result
}

write_tsv <- function(df, path) {
  write.table(df, file = path, sep = "\t", quote = FALSE, row.names = FALSE,
              col.names = TRUE)
}

main <- function() {
  spec <- list(
    assembly = list(mode = "single", required = TRUE, default = NULL),
    genomad_summary = list(mode = "single", required = TRUE, default = NULL),
    extra = list(mode = "multi", append = TRUE, default = character(0)),
    method = list(mode = "single", default = "tiered"),
    tier_c_short = list(mode = "single", default = "0.975"),
    tier_c_long = list(mode = "single", default = "0.997"),
    expected_tools = list(mode = "single", default = ""),
    weights = list(mode = "single", default = DEFAULT_WEIGHTS),
    sample_id = list(mode = "single", default = ""),
    include_all_contigs = list(mode = "single", default = "false"),
    out_fasta = list(mode = "single", required = TRUE, default = NULL),
    out_predictions = list(mode = "single", required = TRUE, default = NULL),
    out_consensus = list(mode = "single", required = TRUE, default = NULL)
  )
  args <- parse_cli(commandArgs(trailingOnly = TRUE), spec)
  if (!(args$include_all_contigs %in% c("true", "false")))
    die("--include-all-contigs must be true or false")

  method <- args$method
  if (!(method %in% METHOD_CHOICES)) {
    die(sprintf("argument --method: invalid choice: %s (choose from %s)",
                py_repr(method), paste(sprintf("'%s'", METHOD_CHOICES), collapse = ", ")))
  }

  short <- tier_threshold(args$tier_c_short, "tier-c-short")
  long <- tier_threshold(args$tier_c_long, "tier-c-long")
  dss <- read_fasta_dss(args$assembly)
  ids <- fasta_ids(dss)
  widths <- width(dss)
  gc_counts <- as.numeric(letterFrequency(dss, "GC")[, "G|C"])
  gcs <- ifelse(widths == 0L, 0.0, gc_counts / widths)
  calls <- list()
  calls[["genomad"]] <- parse_genomad(args$genomad_summary)
  sources <- list(genomad = args$genomad_summary)
  for (extra in args$extra) {
    tool <- identify_extra(extra)
    if (is.null(tool)) {
      cat(paste0("warning: unrecognized extra prediction file ", extra, "\n"), file = stderr())
      next
    }
    if (tool %in% names(sources)) {
      die(sprintf("Duplicate prediction source for tool %s: %s; first source %s",
                  tool, extra, sources[[tool]]))
    }
    sources[[tool]] <- extra
    calls[[tool]] <- if (tool == "plasx") parse_plasx(extra) else parse_generic_predictions(extra, tool)
  }

  # Pin the configured tool set: missing predictions stay active as unknown,
  # so a failed tool run never shrinks the voting denominator.
  expected_tools <- unique(trimws(strsplit(args$expected_tools, ",", fixed = TRUE)[[1L]]))
  expected_tools <- expected_tools[nzchar(expected_tools)]
  invalid_expected <- setdiff(expected_tools, ENSEMBLE_TOOLS)
  if (length(invalid_expected) > 0L)
    die(sprintf("argument --expected-tools: unknown tool %s (choose from %s)",
                py_repr(invalid_expected[1L]), paste(ENSEMBLE_TOOLS, collapse = ", ")))
  if (length(expected_tools) > 0L && !("genomad" %in% expected_tools))
    die("argument --expected-tools: genomad is mandatory and must be listed")
  for (tool in setdiff(expected_tools, names(calls))) {
    cat(paste0("warning: configured tool ", tool, " produced no predictions; ",
               "recorded as unknown with the active-tool denominator unchanged\n"),
        file = stderr())
    calls[[tool]] <- empty_calls()
  }

  for (tool in names(calls)) {
    unresolved <- setdiff(calls[[tool]]$id, ids)
    if (length(unresolved) > 0L)
      die(sprintf("Unresolved prediction ID '%s' from %s at %s: not found in assembly sequences",
                  unresolved[1L], tool, sources[[tool]]))
  }

  weights <- parse_weights(args$weights)
  active <- names(calls)
  total_weight <- sum(vapply(active, function(t) weight_of(weights, t), numeric(1)))
  if (method == "weighted_vote" && (!is.finite(total_weight) || total_weight <= 0))
    die(sprintf("Invalid consensus weights: active total must be finite and positive for weighted_vote (active: %s; specification: %s)",
                paste(active, collapse = ","), py_repr(args$weights)))
  requested_method <- method
  n_active <- length(active)
  if (method == "tiered" && n_active < length(ENSEMBLE_TOOLS)) method <- "majority_vote"
  if (n_active == 1L) method <- "single_tool"
  all_contigs <- unique(unlist(lapply(calls, function(x) x$id), use.names = FALSE))
  if (args$include_all_contigs == "true" || method == "tiered") all_contigs <- ids
  all_contigs <- sort(as.character(all_contigs), method = "radix")
  n <- length(all_contigs)
  idx <- match(all_contigs, ids)
  state <- matrix("not_evaluated", n, length(ENSEMBLE_TOOLS), dimnames = list(NULL, ENSEMBLE_TOOLS))
  predictions <- list()
  for (tool in active) {
    x <- calls[[tool]]
    ord <- order(x$id, method = "radix")
    cid <- x$id[ord]
    loc <- match(cid, ids)
    classification <- ifelse(x$is_plasmid[ord], "plasmid", "not_called_plasmid")
    state[, tool] <- "unknown"
    state[match(cid, all_contigs), tool] <- classification
    score <- sprintf(if (tool %in% c("plasx", "plasme")) "%.17g" else "%.4g", x$score[ord])
    predictions[[tool]] <- data.frame(contig_id = cid, sample_id = rep(args$sample_id, length(cid)),
               tool_id = rep(tool, length(cid)), plasmid_score = score,
               classification = classification, length = widths[loc],
               gc_content = sprintf("%.4f", gcs[loc]), source_classification = x$raw_class[ord],
               stringsAsFactors = FALSE)
  }
  votes <- state[, active, drop = FALSE]
  positive <- votes == "plasmid"
  negative <- votes == "not_called_plasmid"
  count <- rowSums(positive)
  majority <- count > n_active / 2
  if (method == "tiered") {
    m <- calls$plasme
    im <- match(all_contigs, m$id)
    tiers <- tiered_calls(count, positive[, "plasme"], widths[idx], m$evidence[im],
                          m$source_score[im], short, long)
    call <- tiers$candidate_tier != "not_selected"
  } else if (method == "weighted_vote") {
    tool_weights <- vapply(active, function(t) weight_of(weights, t), numeric(1))
    call <- rowSums(sweep(positive, 2L, tool_weights, "*")) / total_weight >= 0.5
  } else {
    call <- switch(method, intersection = count == n_active, majority_vote = majority,
                   single_tool = positive[, "genomad"])
  }
  decision <- function(x) ifelse(x, "plasmid", "not_selected")
  evidence <- ifelse(count > 0 & rowSums(negative) > 0, "tool_disagreement",
                     ifelse(count > 1, "multiple_tool_support",
                            ifelse(count == 1, "single_tool_support", "insufficient_support")))
  cons_df <- data.frame(
    contig_id = all_contigs, sample_id = rep(args$sample_id, n),
    plasmid_call = decision(call), supporting_tools = tool_names(positive),
    conflicting_tools = tool_names(negative), consensus_method = rep(method, n),
    length = widths[idx], gc_content = sprintf("%.4f", gcs[idx]), plasmid_count = count,
    combined_prediction = decision(if (method == "tiered") call else majority),
    state, requested_method = rep(requested_method, n),
    active_tools = rep(paste(active, collapse = ";"), n), evidence_status = evidence,
    unknown_tools = tool_names(votes == "unknown"), stringsAsFactors = FALSE)
  if (method == "tiered") cons_df <- cbind(cons_df, tiers)
  n_plasmid <- sum(call)
  write_tsv(do.call(rbind, predictions), args$out_predictions)
  write_tsv(cons_df, args$out_consensus)

  keep <- unique(cons_df$contig_id[cons_df$plasmid_call == "plasmid"])
  keep_idx <- which(ids %in% keep)
  if (length(keep_idx) > 0L) {
    out <- dss[keep_idx]
    names(out) <- ids[keep_idx]
    writeXStringSet(out, args$out_fasta, width = 80L)
  } else {
    file.create(args$out_fasta)
  }

  cat(sprintf("consensus: %d/%d contigs called plasmid (%s, tools: %s)\n",
              n_plasmid, nrow(cons_df), method, paste(active, collapse = ", ")))
}

main()
